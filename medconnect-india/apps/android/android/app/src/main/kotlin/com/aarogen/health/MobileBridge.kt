package com.aarogen.health

import android.Manifest
import android.app.*
import android.content.Intent
import android.content.pm.PackageManager
import android.hardware.biometrics.BiometricManager
import android.hardware.biometrics.BiometricPrompt
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.CancellationSignal
import android.provider.Settings
import io.flutter.plugin.common.BinaryMessenger
import io.flutter.plugin.common.MethodChannel
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import java.util.UUID

/** Private explicit PendingIntent target. No public URI or external app link is registered. */
class InboxEntryActivity : Activity() {
    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        val id = intent.getStringExtra("ref")
        if (id != null && runCatching { UUID.fromString(id).toString() == id }.getOrDefault(false)) {
            MobileBridge.offer(id)
            startActivity(Intent(this, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP))
        }
        finish()
    }
}

class MobileBridge(private val host: Activity, messenger: BinaryMessenger) {
    companion object {
        private var pending: String? = null
        private var channel: MethodChannel? = null
        fun offer(id: String) {
            pending = "aarogen://inbox/$id"
            channel?.invokeMethod("pending", null)
        }
    }
    private val bridge = MethodChannel(messenger, "aarogen/mobile")
    private val prefs = host.getSharedPreferences("mobile_ui", Activity.MODE_PRIVATE)
    private val manager = host.getSystemService(NotificationManager::class.java)
    private val keyguard = host.getSystemService(KeyguardManager::class.java)
    private var prompt: MethodChannel.Result? = null
    private var cancellation: CancellationSignal? = null
    private var permission: MethodChannel.Result? = null

    init {
        channel = bridge
        bridge.setMethodCallHandler { call, result ->
            try {
                when (call.method) {
                    "pending" -> { result.success(pending); pending = null }
                    "clear" -> { pending = null; manager.cancelAll(); result.success(null) }
                    "permission" -> {
                        channels(call.argument<Boolean>("hi")==true)
                        result.success(status())
                    }
                    "biometric" -> result.success(strongAvailable())
                    "request" -> request(result, call.argument<Boolean>("hi") == true)
                    "settings" -> {
                        host.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                            Uri.parse("package:" + host.packageName)))
                        result.success(null)
                    }
                    "available" -> result.success(keyguard.isDeviceSecure)
                    "authenticate" -> authenticate(result, call.argument<Boolean>("hi") == true)
                    "build" -> {
                        @Suppress("DEPRECATION")
                        val info = host.packageManager.getPackageInfo(host.packageName, 0)
                        @Suppress("DEPRECATION")
                        result.success(mapOf("version" to info.versionName, "build" to info.versionCode))
                    }
                    else -> result.notImplemented()
                }
            } catch (_: Exception) {
                if (prompt === result) prompt = null
                if (permission === result) permission = null
                result.error("UNAVAILABLE","Device option unavailable",null)
            }
        }
    }

    private fun status(): String {
        if (Build.VERSION.SDK_INT >= 33 &&
            host.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            return if (prefs.getBoolean("asked",false) &&
                !host.shouldShowRequestPermissionRationale(Manifest.permission.POST_NOTIFICATIONS)) "settings" else "denied"
        }
        return if (manager.areNotificationsEnabled()) "granted" else "settings"
    }

    private fun channels(hi:Boolean) {
        if (Build.VERSION.SDK_INT >= 26) {
            val titles = if (hi) listOf("खाता","बुकिंग","मुलाकात","दस्तावेज़","सुरक्षा","कार्य")
                         else listOf("Account","Bookings","Appointments","Documents","Security","Work")
            listOf("updates","booking","appointments","documents","security","operations").forEachIndexed { i, id ->
                val c = NotificationChannel(id, titles[i], NotificationManager.IMPORTANCE_DEFAULT)
                c.lockscreenVisibility = Notification.VISIBILITY_SECRET
                manager.createNotificationChannel(c)
            }
        }
    }

    private fun request(result:MethodChannel.Result,hi:Boolean){
        channels(hi)
        if (Build.VERSION.SDK_INT >= 33 && status()=="denied" && permission==null) {
            permission=result
            prefs.edit().putBoolean("asked",true).apply()
            host.requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 6051)
        } else result.success(status())
    }

    fun onPermission(code:Int) {
        if (code==6051) { permission?.success(status()); permission=null }
    }

    private fun complete(ok:Boolean) {
        val result=prompt
        prompt=null
        cancellation=null
        result?.success(ok)
    }

    private val alias="aarogen.app.lock.enrollment.v1"

    private fun strongAvailable():Boolean = Build.VERSION.SDK_INT>=30 &&
        host.getSystemService(BiometricManager::class.java)
            .canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_STRONG)==BiometricManager.BIOMETRIC_SUCCESS

    // Only offer biometrics after credential verification established this enrollment.
    // Missing or invalidated keys always require a fresh screen credential.
    private fun sameEnrollment():Boolean = runCatching {
        if (!strongAvailable()) return false
        val store=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val key=store.getKey(alias,null) ?: return false
        Cipher.getInstance("AES/GCM/NoPadding").init(Cipher.ENCRYPT_MODE,key)
        true
    }.getOrDefault(false)

    private fun rememberEnrollment(){
        if(Build.VERSION.SDK_INT<30) return
        runCatching {
            KeyStore.getInstance("AndroidKeyStore").apply { load(null); deleteEntry(alias) }
            if(!strongAvailable()) return
            val generator=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore")
            generator.init(KeyGenParameterSpec.Builder(alias,KeyProperties.PURPOSE_ENCRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setUserAuthenticationRequired(true)
                .setUserAuthenticationParameters(0,KeyProperties.AUTH_BIOMETRIC_STRONG)
                .setInvalidatedByBiometricEnrollment(true).build())
            generator.generateKey()
        }
    }

    @Suppress("DEPRECATION")
    private fun authenticate(result:MethodChannel.Result, hi:Boolean) {
        if (prompt!=null || !keyguard.isDeviceSecure) { result.success(false); return }
        prompt=result
        val title=if (hi) "AAROGEN अनलॉक करें" else "Unlock AAROGEN"
        if (Build.VERSION.SDK_INT>=30) {
            val signal=CancellationSignal()
            cancellation=signal
            val allowBiometric=sameEnrollment()
            val methods=if(allowBiometric) BiometricManager.Authenticators.BIOMETRIC_STRONG or
                BiometricManager.Authenticators.DEVICE_CREDENTIAL else BiometricManager.Authenticators.DEVICE_CREDENTIAL
            val promptUi=BiometricPrompt.Builder(host).setTitle(title).setAllowedAuthenticators(methods).build()
            promptUi.authenticate(signal,host.mainExecutor,object:BiometricPrompt.AuthenticationCallback(){
                override fun onAuthenticationSucceeded(value:BiometricPrompt.AuthenticationResult) {
                    if(prompt!==result)return
                    if(value.authenticationType==BiometricPrompt.AUTHENTICATION_RESULT_TYPE_DEVICE_CREDENTIAL){
                        rememberEnrollment()
                        complete(true)
                    }else complete(allowBiometric && sameEnrollment())
                }
                override fun onAuthenticationError(code:Int,message:CharSequence) { complete(false) }
            })
        } else {
            val intent=keyguard.createConfirmDeviceCredentialIntent(title,null)
            if (intent==null) complete(false) else host.startActivityForResult(intent,6052)
        }
    }

    fun onResult(code:Int,ok:Boolean){ if(code==6052) complete(ok) }
    fun dispose() {
        if (channel === bridge) channel=null
        cancellation?.cancel()
        complete(false)
        permission?.success("denied")
        permission=null
        bridge.setMethodCallHandler(null)
    }
}
