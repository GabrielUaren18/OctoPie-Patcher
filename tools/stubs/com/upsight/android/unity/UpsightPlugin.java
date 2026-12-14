package com.upsight.android.unity;

/**
 * Stub for the removed Upsight SDK. The game's C# code calls these methods
 * through JNI; every method returns a harmless default.
 */
public class UpsightPlugin {

    private static final UpsightPlugin INSTANCE = new UpsightPlugin();

    public static UpsightPlugin instance() {
        return INSTANCE;
    }

    public String getAppToken() {
        return "stub";
    }

    public String getPublicKey() {
        return "stub";
    }

    public String getSid() {
        return "stub";
    }

    public String getPluginVersion() {
        return "stub";
    }

    public boolean getOptOutStatus() {
        return false;
    }

    public void setOptOutStatus(boolean optOutStatus) {
    }

    public void setLoggerLevel(String level) {
    }

    public void setUserAttributesString(String key, String value) {
    }

    public void setUserAttributesFloat(String key, float value) {
    }

    public void setUserAttributesInt(String key, int value) {
    }

    public void setUserAttributesBool(String key, boolean value) {
    }

    public String getUserAttributesString(String key) {
        return "";
    }

    public float getUserAttributesFloat(String key) {
        return 0f;
    }

    public int getUserAttributesInt(String key) {
        return 0;
    }

    public boolean getUserAttributesBool(String key) {
        return false;
    }

    public String getManagedString(String key) {
        return "";
    }

    public float getManagedFloat(String key) {
        return 0f;
    }

    public int getManagedInt(String key) {
        return 0;
    }

    public boolean getManagedBool(String key) {
        return false;
    }

    public void setShouldSynchronizeManagedVariables(boolean shouldSynchronize) {
    }

    public boolean isContentReadyForBillboardWithScope(String scope) {
        return false;
    }

    public void prepareBillboard(String scope) {
    }

    public void destroyBillboard(String scope) {
    }

    public void recordAnalyticsEvent(String eventName, String properties) {
    }

    public void recordMilestoneEvent(String scope, String properties) {
    }

    public void recordMonetizationEvent(float totalPrice, String currency, String product,
                                        float price, String resolution, int quantity, String properties) {
    }

    public void recordGooglePlayPurchase(int quantity, String currency, float price, float totalPrice,
                                         String product, int responseCode, String inAppPurchaseData,
                                         String inAppDataSignature, String properties) {
    }

    public void registerForPushNotifications() {
    }

    public void unregisterForPushNotifications() {
    }

    public void setLocation(double lat, double lon, String timezone) {
    }

    public void purgeLocation() {
    }
}
