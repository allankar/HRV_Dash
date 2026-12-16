package dk.hrv.udpinfo;

import android.content.Context;
import android.os.Binder;
import android.os.IBinder;
import android.os.Parcel;
import android.os.RemoteException;

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;

/**
 * Direkte bro til den originale Honda Connect-radios interne Power MCU (SPI-CPUCOM)
 * via /system/framework/ada-ext.jar (PowerMcuComService + AutomotiveManager).
 *
 * Bruger hverken root, ekstra JAR-filer eller Wi-Fi/UDP.
 * Når ESP32-tilstand er valgt, oprettes/startes denne klasse slet ikke (0 CPU / 0 RAM).
 */
public final class InternalCanBridge {

    public static final class Snapshot {
        // Kørsel & motor
        public int speedKmh;
        public int rpm;
        public float coolantC;
        public float intakeC;
        public boolean hasTemp;

        // Lys, viskere, bremse, gear, førerdør
        public boolean blinkLeft;
        public boolean blinkRight;
        public int wiperMode;     // 0=off, 1=auto, 2=lav, 3=høj
        public int lightMode;     // 0=off, 1=pos, 2=nær, 3=fjern
        public boolean brakeOn;
        public int brakePress;
        public boolean epbOn;
        public boolean reverse;
        public boolean doorFl;
        public boolean fogFront;
        public boolean fogRear;

        // Ratvinkel (rå 12-bit fortegn -> grader * 10)
        public float steerDeg;
        public boolean hasSteer;

        // Klima / HVAC (0x0EF95251)
        public boolean hasClimate;
        public int climFan;
        public int climTempL10;
        public int climTempR10;
        public int climMode;
        public int climAc;
        public boolean climRecirc;
        public boolean climRearDef;
        public boolean climSync;

        // B-CAN Trip / Forbrug / Rækkevidde
        public long tripA10;          // 0,1 km/bit
        public int rangeKm = -1;      // -1 = ukendt
        public int rangeUnit = -1;    // -1 = ukendt, 0 = km, 1 = miles
        public int tripAvg10;
        public int tripAvgUnit = -1;
        public int driveAvg10;
        public int prevAvg10;
        public int driveAvgUnit = -1;
        public float instKmL;         // Estimeret fra B-CAN 0x000A øjeblikkeligt forbrug
        public boolean hasInstFuel;

        // Status
        public long lastBcanMs;
        public long lastFcanMs;
    }

    public interface Listener {
        void onInternalCanUpdate(Snapshot snap);
        void onInternalCanError(String message);
    }

    private static final String DESC_CPU_CB =
            "com.fujitsu_ten.displayaudio.powermcucom.IinterCpuComCallBack";
    private static final String DESC_AUTO_CB =
            "com.fujitsu_ten.displayaudio.automotiveservice.IAutomotiveServiceCallBack";

    // Kun de 11 B-CAN ID'er appen faktisk bruger (minimal SPI/CPU-belastning)
    private static final int[] SUB_BCAN_IDS = new int[] {
            1,  // 0x0EF95251 Klima / Elbagrude
            2,  // 0x12F81010 Blink / Tågebaglys status
            3,  // 0x12F85050 Hastighed & RPM (10 Hz)
            4,  // 0x12F85150 Håndbremse / IG
            9,  // 0x12F95F50 Trip A
            10, // 0x12F96050 Øjeblikkeligt forbrug (bar)
            11, // 0x12F96150 Trip A snitforbrug
            12, // 0x12F96250 Rækkevidde (km)
            14, // 0x12F96B50 OneDrive snitforbrug (nu / forrige)
            15, // 0x12F97150 Ratvinkel (10 Hz)
            20  // 0x0AF87010 Fjernlys, blinkarm, tågelys for
    };

    // Kun de 6 bekræftede F-CAN ID'er appen bruger (polles ved 4 Hz)
    private static final int[] POLL_FCAN_IDS = new int[] {
            0x2003, // 0x17C RPM & Bremsepedal
            0x2005, // 0x1A4 Bremsetryk analog
            0x2006, // 0x1A6 Lys, EPB, Bakgear, Førerdør FL
            0x200A, // 0x294 Blink V/H, Visker
            0x200C, // 0x324 Kølevand & Indsugning (IAT)
            0x2040  // Ratvinkel på F-CAN
    };

    private final Context ctx;
    private final String pkgName;
    private final Listener listener;
    private final Object stateLock = new Object();
    private final Snapshot state = new Snapshot();

    private volatile boolean running = false;
    private Thread pollThread = null;
    private Object powerMcuMgr = null;
    private Object autoMgr = null;
    private Object autoCbProxy = null;
    private long lastEmitMs = 0L;

    public InternalCanBridge(Context context, Listener listener) {
        this.ctx = context.getApplicationContext();
        this.pkgName = this.ctx.getPackageName();
        this.listener = listener;
    }

    public boolean isRunning() {
        return running;
    }

    public boolean start() {
        if (running) return true;
        running = true;

        ClassLoader cl = InternalCanBridge.class.getClassLoader();
        boolean anyService = false;

        // 1. AutomotiveManager (ekstra backup til VSP / NE / PKB)
        try {
            autoMgr = ctx.getSystemService("automotive");
            if (autoMgr != null) {
                Class<?> autoCbIface = Class.forName(DESC_AUTO_CB, false, cl);
                final Binder autoBinder = new Binder() {
                    @Override
                    protected boolean onTransact(int code, Parcel data, Parcel reply, int flags) throws RemoteException {
                        if (code == INTERFACE_TRANSACTION) {
                            reply.writeString(DESC_AUTO_CB);
                            return true;
                        }
                        try {
                            data.enforceInterface(DESC_AUTO_CB);
                            if (code == 2) {
                                int vsp = data.readInt();
                                int ne = data.readInt();
                                synchronized (stateLock) {
                                    if (vsp >= 0 && vsp < 300) state.speedKmh = vsp;
                                    if (ne >= 0 && ne < 10000) state.rpm = ne;
                                    state.lastBcanMs = System.currentTimeMillis();
                                }
                                emitIfDue(false);
                            } else if (code == 4) {
                                int pkb = data.readByte() & 0xFF;
                                synchronized (stateLock) {
                                    state.epbOn = (pkb != 0);
                                    state.lastBcanMs = System.currentTimeMillis();
                                }
                                emitIfDue(true);
                            }
                            if (reply != null && (flags & IBinder.FLAG_ONEWAY) == 0) {
                                reply.writeNoException();
                            }
                        } catch (Throwable ignored) {
                        }
                        return true;
                    }
                };
                autoCbProxy = makeInterfaceProxy(autoCbIface, autoBinder);
                autoMgr.getClass()
                        .getMethod("registNotifyInfoCallBack", String.class, autoCbIface)
                        .invoke(autoMgr, pkgName, autoCbProxy);
                anyService = true;
            }
        } catch (Throwable ignored) {
        }

        // 2. PowerMcuComService (B-CAN push + F-CAN 4 Hz poll)
        try {
            powerMcuMgr = ctx.getSystemService("PowerMcuComService");
            if (powerMcuMgr == null) {
                if (!anyService) {
                    running = false;
                    if (listener != null) {
                        listener.onInternalCanError("PowerMcuComService ikke fundet på enheden");
                    }
                    return false;
                }
                return true;
            }

            Class<?> cpuCbIface = Class.forName(DESC_CPU_CB, false, cl);
            final Binder cpuBinder = new Binder() {
                @Override
                protected boolean onTransact(int code, Parcel data, Parcel reply, int flags) throws RemoteException {
                    if (code == INTERFACE_TRANSACTION) {
                        reply.writeString(DESC_CPU_CB);
                        return true;
                    }
                    try {
                        data.enforceInterface(DESC_CPU_CB);
                        if (code == 4) { // receiveFcanCmd(int rawId, byte[] packed)
                            int rawId = data.readInt();
                            byte[] buf = data.createByteArray();
                            handlePackedFcanReply(rawId, buf);
                        } else if (code == 5) { // receiveBcanCmd(int canId, byte[] data)
                            int canId = data.readInt();
                            byte[] buf = data.createByteArray();
                            handleBcanFrame(canId, buf);
                        }
                        if (reply != null && (flags & IBinder.FLAG_ONEWAY) == 0) {
                            reply.writeNoException();
                        }
                    } catch (Throwable ignored) {
                    }
                    return true;
                }
            };
            Object cpuCbProxy = makeInterfaceProxy(cpuCbIface, cpuBinder);

            powerMcuMgr.getClass()
                    .getMethod("registFcanCmdNotification", String.class, cpuCbIface)
                    .invoke(powerMcuMgr, pkgName, cpuCbProxy);

            powerMcuMgr.getClass()
                    .getMethod("registBcanCmdMultiNotification", String.class, int[].class, cpuCbIface)
                    .invoke(powerMcuMgr, pkgName, SUB_BCAN_IDS, cpuCbProxy);

            pollThread = new Thread(new Runnable() {
                @Override
                public void run() {
                    Method sendFcan = null;
                    try {
                        sendFcan = powerMcuMgr.getClass().getMethod("sendFcanCmd", int[].class);
                    } catch (Throwable ignored) {
                    }
                    while (running && sendFcan != null) {
                        try {
                            sendFcan.invoke(powerMcuMgr, (Object) POLL_FCAN_IDS);
                            Thread.sleep(250L);
                        } catch (InterruptedException e) {
                            break;
                        } catch (Throwable ignored) {
                            try {
                                Thread.sleep(500L);
                            } catch (InterruptedException ie) {
                                break;
                            }
                        }
                    }
                }
            }, "InternalCanFcanPoller");
            pollThread.start();
            return true;
        } catch (Throwable t) {
            Throwable cause = (t.getCause() != null) ? t.getCause() : t;
            stop();
            if (listener != null) {
                listener.onInternalCanError("Intern CAN fejl: " + cause.getClass().getSimpleName());
            }
            return false;
        }
    }

    public void stop() {
        running = false;
        if (pollThread != null) {
            pollThread.interrupt();
            pollThread = null;
        }
        if (powerMcuMgr != null) {
            try {
                powerMcuMgr.getClass()
                        .getMethod("unregistNotificationAll", String.class)
                        .invoke(powerMcuMgr, pkgName);
            } catch (Throwable ignored) {
            }
            powerMcuMgr = null;
        }
        if (autoMgr != null && autoCbProxy != null) {
            try {
                Class<?> autoCbIface = Class.forName(DESC_AUTO_CB, false, InternalCanBridge.class.getClassLoader());
                autoMgr.getClass()
                        .getMethod("unregistAllCallbacks", String.class, autoCbIface)
                        .invoke(autoMgr, pkgName, autoCbProxy);
            } catch (Throwable ignored) {
            }
        }
        autoMgr = null;
        autoCbProxy = null;
    }

    private void handlePackedFcanReply(int rawId, byte[] buf) {
        if (!running || buf == null) return;
        if (buf.length >= 12) {
            int count = buf[0] & 0xFF;
            if (count > 0 && (1 + count * 11) == buf.length) {
                byte[] frame = new byte[8];
                for (int i = 0; i < count; i++) {
                    int off = 1 + i * 11;
                    int mappedId = ((buf[off] & 0xFF) << 8) | (buf[off + 1] & 0xFF);
                    System.arraycopy(buf, off + 3, frame, 0, 8);
                    handleFcanFrame(mappedId, frame);
                }
                emitIfDue(false);
                return;
            }
        }
        handleFcanFrame(rawId, buf);
        emitIfDue(false);
    }

    private void handleFcanFrame(int mappedId, byte[] b) {
        if (b == null || b.length < 2) return;
        long now = System.currentTimeMillis();
        boolean urgent = false;
        synchronized (stateLock) {
            state.lastFcanMs = now;
            switch (mappedId) {
                case 0x2003: // 0x17C: RPM (B2..B3) & Bremsepedal (B4 bit 0)
                    if (b.length >= 5) {
                        int rpm = ((b[2] & 0xFF) << 8) | (b[3] & 0xFF);
                        if (rpm < 10000) state.rpm = rpm;
                        boolean brk = (b[4] & 0x01) != 0;
                        if (brk != state.brakeOn) {
                            state.brakeOn = brk;
                            urgent = true;
                        }
                    }
                    break;

                case 0x2005: // 0x1A4: Bremsetryk analog (B0..B1)
                    state.brakePress = ((b[0] & 0xFF) << 8) | (b[1] & 0xFF);
                    break;

                case 0x2006: // 0x1A6: Lys, EPB, Bakgear, Førerdør FL
                    if (b.length >= 8) {
                        int lgt = b[0] & 0x03;
                        boolean epb = (b[0] & 0x04) != 0;
                        boolean rev = (b[2] & 0x04) != 0;
                        boolean fl = (b[7] & 0x80) != 0;
                        if (lgt != state.lightMode || epb != state.epbOn
                                || rev != state.reverse || fl != state.doorFl) {
                            state.lightMode = lgt;
                            state.epbOn = epb;
                            state.reverse = rev;
                            state.doorFl = fl;
                            urgent = true;
                        }
                    }
                    break;

                case 0x200A: // 0x294: Blink V/H, Visker
                    boolean bl = (b[0] & 0x20) != 0;
                    boolean br = (b[0] & 0x40) != 0;
                    int wip = (b[0] >> 3) & 0x03;
                    if (bl != state.blinkLeft || br != state.blinkRight || wip != state.wiperMode) {
                        state.blinkLeft = bl;
                        state.blinkRight = br;
                        state.wiperMode = wip;
                        urgent = true;
                    }
                    break;

                case 0x200C: // 0x324: Kølevand (B0 - 40) & Indsugning IAT (B1 - 40)
                    state.coolantC = (b[0] & 0xFF) - 40f;
                    state.intakeC = (b[1] & 0xFF) - 40f;
                    state.hasTemp = true;
                    break;

                case 0x2040: // Ratvinkel på F-CAN
                    state.steerDeg = decodeSteeringDeg(b[0] & 0xFF, b[1] & 0xFF);
                    state.hasSteer = true;
                    break;
            }
        }
        if (urgent) {
            emitIfDue(true);
        }
    }

    private void handleBcanFrame(int canId, byte[] b) {
        if (!running || b == null || b.length < 2) return;
        long now = System.currentTimeMillis();
        boolean urgent = false;
        synchronized (stateLock) {
            state.lastBcanMs = now;
            switch (canId) {
                case 1: // 0x0EF95251: Klima & Elbagrude
                    if (b.length >= 6) {
                        int rawFan = b[0] & 0x0F;
                        int fan = (rawFan == 0x0F) ? 0 : rawFan;
                        int tL10 = ((b[1] & 0xFF) * 10) / 4;
                        int tR10 = ((b[2] & 0xFF) * 10) / 4;
                        int mode = b[3] & 0xFF;
                        int ac = b[4] & 0xF0;
                        boolean rec = (b[4] & 0x0C) == 0x08;
                        boolean rdef = (b[4] & 0x01) != 0;
                        boolean sync = (b[5] & 0x40) != 0;
                        if (fan != state.climFan || tL10 != state.climTempL10
                                || tR10 != state.climTempR10 || mode != state.climMode
                                || ac != state.climAc || rec != state.climRecirc
                                || rdef != state.climRearDef || sync != state.climSync) {
                            state.climFan = fan;
                            state.climTempL10 = tL10;
                            state.climTempR10 = tR10;
                            state.climMode = mode;
                            state.climAc = ac;
                            state.climRecirc = rec;
                            state.climRearDef = rdef;
                            state.climSync = sync;
                            state.hasClimate = (fan > 0 || tL10 > 0 || mode != 0 || ac != 0 || rdef);
                            urgent = true;
                        }
                    }
                    break;

                case 2: // 0x12F81010: Blinklys & Tågebaglys status
                    if (b.length >= 3) {
                        boolean rfog = (b[1] & 0x02) != 0;
                        boolean bl = (b[2] & 0x10) != 0;
                        boolean br = (b[2] & 0x08) != 0;
                        if (rfog != state.fogRear || bl != state.blinkLeft || br != state.blinkRight) {
                            state.fogRear = rfog;
                            state.blinkLeft = bl;
                            state.blinkRight = br;
                            urgent = true;
                        }
                    }
                    break;

                case 3: // 0x12F85050: Hastighed (B0) & RPM (B1..B2) 10 Hz
                    if (b.length >= 3) {
                        int spd = b[0] & 0xFF;
                        int rpm = ((b[1] & 0xFF) << 8) | (b[2] & 0xFF);
                        if (spd < 255) state.speedKmh = spd;
                        if (rpm < 10000) state.rpm = rpm;
                    }
                    break;

                case 4: // 0x12F85150: Håndbremse PKB (B1 bit 1)
                    if (b.length >= 2) {
                        boolean epb = (b[1] & 0x02) != 0;
                        if (epb != state.epbOn) {
                            state.epbOn = epb;
                            urgent = true;
                        }
                    }
                    break;

                case 9: // 0x12F95F50: Trip A (0,1 km/bit)
                    if (b.length >= 3) {
                        long trp = ((long) (b[0] & 0x03) << 15)
                                | ((long) (b[1] & 0xFF) << 7)
                                | ((b[2] & 0xFF) >> 1);
                        if (trp != 0x1FFFFL) {
                            state.tripA10 = trp;
                        }
                    }
                    break;

                case 10: // 0x12F96050: Øjeblikkeligt forbrug (bar)
                    if (b.length >= 6) {
                        int unit = (b[4] >> 6) & 0x03;
                        int seg = b[4] & 0x3F;
                        int maxCode = b[5] & 0x0F;
                        float kml;
                        if (state.speedKmh < 1) {
                            kml = 0f;
                        } else if (seg == 0) {
                            kml = 99.9f; // Motorbremsning / fuel-cut
                        } else if (unit == 3) { // L/100km
                            float maxL100 = (maxCode == 4) ? 30f : 20f;
                            float l100 = (seg / 21.0f) * maxL100;
                            kml = (l100 > 0.2f) ? Math.min(99.9f, 100f / l100) : 99.9f;
                        } else {
                            float maxKml = (maxCode == 4) ? 40f : 30f;
                            kml = Math.min(99.9f, (seg / 21.0f) * maxKml);
                        }
                        state.instKmL = kml;
                        state.hasInstFuel = true;
                    }
                    break;

                case 11: // 0x12F96150: Trip A snitforbrug
                    if (b.length >= 2) {
                        int a = ((b[0] & 0x07) << 8) | (b[1] & 0xFF);
                        if (a <= 2045) {
                            state.tripAvg10 = a;
                            state.tripAvgUnit = (b[0] >> 6) & 0x03;
                        }
                    }
                    break;

                case 12: // 0x12F96250: Rækkevidde (km)
                    if (b.length >= 2) {
                        int r = ((b[0] & 0x07) << 8) | (b[1] & 0xFF);
                        int unit = (b[0] >> 7) & 0x01;
                        state.rangeUnit = unit;
                        if (r <= 2045) {
                            state.rangeKm = (unit == 1) ? (int) ((r * 1609L + 500L) / 1000L) : r;
                        }
                    }
                    break;

                case 14: // 0x12F96B50: OneDrive snitforbrug (nu & forrige tur)
                    if (b.length >= 3) {
                        int u = (b[0] >> 6) & 0x03;
                        int cur = ((b[0] & 0x3F) << 5) | ((b[1] & 0xF8) >> 3);
                        int prev = ((b[1] & 0x07) << 8) | (b[2] & 0xFF);
                        state.driveAvgUnit = u;
                        if (cur <= 2045) state.driveAvg10 = cur;
                        if (prev <= 2045) state.prevAvg10 = prev;
                    }
                    break;

                case 15: // 0x12F97150: Ratvinkel (10 Hz)
                    if (b.length >= 3) {
                        state.steerDeg = decodeSteeringDeg(b[1] & 0xFF, b[2] & 0xFF);
                        state.hasSteer = true;
                    }
                    break;

                case 20: // 0x0AF87010: Fjernlys, Tågelys for
                    if (b.length >= 2) {
                        boolean ffog = (b[1] & 0x20) != 0;
                        boolean highBeam = (b[0] & 0x04) != 0;
                        if (ffog != state.fogFront) {
                            state.fogFront = ffog;
                            urgent = true;
                        }
                        if (highBeam && state.lightMode < 3) {
                            state.lightMode = 3;
                            urgent = true;
                        }
                    }
                    break;
            }
        }
        emitIfDue(urgent);
    }

    private static float decodeSteeringDeg(int hi, int lo) {
        int raw12 = ((hi & 0x0F) << 8) | lo;
        if ((raw12 & 0x800) != 0) {
            raw12 -= 0x1000;
        }
        return raw12 * 0.1f;
    }

    private void emitIfDue(boolean force) {
        if (!running || listener == null) return;
        long now = System.currentTimeMillis();
        if (!force && (now - lastEmitMs) < 120L) return;
        lastEmitMs = now;

        Snapshot copy = new Snapshot();
        synchronized (stateLock) {
            copy.speedKmh = state.speedKmh;
            copy.rpm = state.rpm;
            copy.coolantC = state.coolantC;
            copy.intakeC = state.intakeC;
            copy.hasTemp = state.hasTemp;
            copy.blinkLeft = state.blinkLeft;
            copy.blinkRight = state.blinkRight;
            copy.wiperMode = state.wiperMode;
            copy.lightMode = state.lightMode;
            copy.brakeOn = state.brakeOn;
            copy.brakePress = state.brakePress;
            copy.epbOn = state.epbOn;
            copy.reverse = state.reverse;
            copy.doorFl = state.doorFl;
            copy.fogFront = state.fogFront;
            copy.fogRear = state.fogRear;
            copy.steerDeg = state.steerDeg;
            copy.hasSteer = state.hasSteer;
            copy.hasClimate = state.hasClimate;
            copy.climFan = state.climFan;
            copy.climTempL10 = state.climTempL10;
            copy.climTempR10 = state.climTempR10;
            copy.climMode = state.climMode;
            copy.climAc = state.climAc;
            copy.climRecirc = state.climRecirc;
            copy.climRearDef = state.climRearDef;
            copy.climSync = state.climSync;
            copy.tripA10 = state.tripA10;
            copy.rangeKm = state.rangeKm;
            copy.rangeUnit = state.rangeUnit;
            copy.tripAvg10 = state.tripAvg10;
            copy.tripAvgUnit = state.tripAvgUnit;
            copy.driveAvg10 = state.driveAvg10;
            copy.prevAvg10 = state.prevAvg10;
            copy.driveAvgUnit = state.driveAvgUnit;
            copy.instKmL = state.instKmL;
            copy.hasInstFuel = state.hasInstFuel;
            copy.lastBcanMs = state.lastBcanMs;
            copy.lastFcanMs = state.lastFcanMs;
        }
        listener.onInternalCanUpdate(copy);
    }

    private static Object makeInterfaceProxy(Class<?> iface, final IBinder binder) {
        return Proxy.newProxyInstance(
                iface.getClassLoader(),
                new Class<?>[] { iface },
                new InvocationHandler() {
                    @Override
                    public Object invoke(Object proxy, Method method, Object[] args) throws Throwable {
                        String n = method.getName();
                        if ("asBinder".equals(n)) return binder;
                        if ("toString".equals(n)) return "InternalCanProxy(" + iface.getSimpleName() + ")";
                        if ("hashCode".equals(n)) return Integer.valueOf(System.identityHashCode(proxy));
                        if ("equals".equals(n)) return Boolean.valueOf(proxy == args[0]);
                        return null;
                    }
                });
    }
}
