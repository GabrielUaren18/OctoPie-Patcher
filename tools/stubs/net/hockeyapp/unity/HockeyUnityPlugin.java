package net.hockeyapp.unity;

/**
 * Stub for the removed HockeyApp SDK. The game's C# code still calls these
 * static methods through JNI; without the class it throws
 * ClassNotFoundException inside the render loop.
 */
public class HockeyUnityPlugin {

    public static void startHockeyAppManager(android.app.Activity activity, String urlString,
                                             String appID, String secret, int authType,
                                             boolean updateManagerEnabled, boolean userMetricsEnabled,
                                             boolean autoSendEnabled) {
    }

    public static void checkForUpdate(android.app.Activity activity, String urlString, String appID) {
    }

    public static void startFeedbackForm(android.app.Activity activity) {
    }

    public static String getVersionCode() {
        return "176";
    }

    public static String getVersionName() {
        return "2.0.0";
    }

    public static String getSdkVersion() {
        return "0";
    }

    public static String getSdkName() {
        return "none";
    }
}
