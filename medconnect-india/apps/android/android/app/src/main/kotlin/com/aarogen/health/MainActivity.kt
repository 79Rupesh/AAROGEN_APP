package com.aarogen.health

import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.pm.ApplicationInfo
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.pdf.PdfRenderer
import android.system.Os
import android.system.OsConstants
import android.os.Build
import android.os.Bundle
import android.os.ParcelFileDescriptor
import android.os.PersistableBundle
import android.os.SystemClock
import android.net.Uri
import android.view.WindowManager
import java.security.MessageDigest
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.embedding.engine.FlutterEngineCache
import io.flutter.embedding.engine.dart.DartExecutor
import io.flutter.plugin.common.MethodChannel
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.util.concurrent.Executors
import kotlin.math.roundToInt

class MainActivity : FlutterActivity() {
    private var mobile: MobileBridge? = null
    private class DocumentBuffer : ByteArrayOutputStream() {
        fun clearBytes() = buf.fill(0)
    }

    private val pdfExecutor = Executors.newSingleThreadExecutor()
    private val documentExecutor = Executors.newSingleThreadExecutor()
    private val integrityExecutor = Executors.newSingleThreadExecutor()
    private var pickerOwner: String? = null
    private var selectedDocument: Uri? = null
    private var selectedAt: Long = 0

    override fun provideFlutterEngine(context: Context): FlutterEngine {
        val cache = FlutterEngineCache.getInstance()
        return cache.get("aarogen_main") ?: FlutterEngine(context.applicationContext).also { engine ->
            engine.dartExecutor.executeDartEntrypoint(DartExecutor.DartEntrypoint.createDefault())
            cache.put("aarogen_main", engine)
        }
    }

    override fun shouldDestroyEngineWithHost(): Boolean = false

    override fun onCreate(savedInstanceState: Bundle?) {
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        super.onCreate(savedInstanceState)
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        setupIntegrityChannel(flutterEngine)
        mobile = MobileBridge(this,flutterEngine.dartExecutor.binaryMessenger)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "aarogen/health_card")
            .setMethodCallHandler { call, result ->
                val id = call.argument<String>("id")
                if (call.method != "copy") {
                    result.notImplemented()
                } else if (id == null || !id.matches(Regex("[0-9]{14}"))) {
                    result.error("HEALTH_ID", "Health ID unavailable", null)
                } else {
                    val clip = ClipData.newPlainText("Health ID", id)
                    clip.description.extras = PersistableBundle().apply {
                        putBoolean("android.content.extra.IS_SENSITIVE", true)
                    }
                    getSystemService(ClipboardManager::class.java).setPrimaryClip(clip)
                    result.success(null)
                }
            }
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "aarogen/document_picker")
            .setMethodCallHandler { call, result ->
                val owner = call.argument<String>("owner")
                when (call.method) {
                    "hasSelection" -> result.success(
                        selectedDocument != null && owner != null && owner == pickerOwner &&
                            SystemClock.elapsedRealtime() - selectedAt <= 120_000
                    )
                    "select" -> {
                        if (owner.isNullOrEmpty()) {
                            result.error("DOCUMENT_SCOPE", "Selection unavailable", null)
                        } else {
                            selectedDocument = null
                            pickerOwner = owner
                            val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                                addCategory(Intent.CATEGORY_OPENABLE)
                                type = "*/*"
                                putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("application/pdf", "image/jpeg", "image/png"))
                            }
                            try {
                                startActivityForResult(intent, 4631)
                                result.success(null)
                            } catch (_: Exception) {
                                pickerOwner = null
                                result.error("DOCUMENT_PICK", "Selection unavailable", null)
                            }
                        }
                    }
                    "take" -> {
                        val uri = selectedDocument
                        val permitted = owner != null && owner == pickerOwner &&
                            SystemClock.elapsedRealtime() - selectedAt <= 120_000
                        selectedDocument = null
                        pickerOwner = null
                        if (uri == null || !permitted) {
                            result.success(null)
                        } else {
                            documentExecutor.execute {
                                try {
                                    val (mime, bytes) = readDocument(uri)
                                    runOnUiThread {
                                        try {
                                            result.success(mapOf("mime" to mime, "bytes" to bytes))
                                        } finally {
                                            bytes.fill(0)
                                        }
                                    }
                                } catch (_: Exception) {
                                    runOnUiThread { result.error("DOCUMENT_INPUT", "File unavailable", null) }
                                }
                            }
                        }
                    }
                    else -> result.notImplemented()
                }
            }
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "aarogen/private_pdf")
            .setMethodCallHandler { call, result ->
                if (call.method != "renderPage") {
                    result.notImplemented()
                    return@setMethodCallHandler
                }
                val bytes = call.argument<ByteArray>("document")
                val index = call.argument<Int>("index")
                if (bytes == null || bytes.size !in 5..(16 * 1024 * 1024) || index == null || index < 0) {
                    bytes?.fill(0)
                    result.error("PDF_INPUT", "Document cannot be opened", null)
                    return@setMethodCallHandler
                }
                pdfExecutor.execute {
                    try {
                        val page = render(bytes, index)
                        runOnUiThread {
                            try { result.success(page) }
                            finally { (page["image"] as? ByteArray)?.fill(0) }
                        }
                    } catch (_: Exception) {
                        runOnUiThread { result.error("PDF_RENDER", "Document cannot be opened", null) }
                    } finally {
                        bytes.fill(0)
                    }
                }
            }
    }

    private fun readSigningCertSha256(): String? {
        return try {
            val pkgInfo = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                packageManager.getPackageInfo(packageName, PackageManager.GET_SIGNING_CERTIFICATES)
            } else {
                @Suppress("DEPRECATION")
                packageManager.getPackageInfo(packageName, PackageManager.GET_SIGNATURES)
            }
            val sigBytes = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                pkgInfo.signingInfo?.apkContentsSigners?.firstOrNull()?.toByteArray()
            } else {
                @Suppress("DEPRECATION")
                pkgInfo.signatures?.firstOrNull()?.toByteArray()
            }
            sigBytes?.let { bytes ->
                MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
            }
        } catch (_: Exception) {
            null
        }
    }

    private fun setupIntegrityChannel(flutterEngine: FlutterEngine) {
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "aarogen/integrity")
            .setMethodCallHandler { call, result ->
                if (call.method != "signals") {
                    result.notImplemented()
                } else {
                    integrityExecutor.execute {
                        val isDebuggable = (applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0
                        val hasTestKeys = Build.TAGS?.contains("test-keys") == true
                        val suPaths = listOf("/system/bin/su", "/system/xbin/su", "/sbin/su", "/system/app/Superuser.apk")
                        val suPresent = suPaths.any { File(it).exists() }
                        val certSha = readSigningCertSha256()
                        runOnUiThread {
                            result.success(
                                mapOf(
                                    "isDebuggable" to isDebuggable,
                                    "hasTestKeys" to hasTestKeys,
                                    "suBinaryPresent" to suPresent,
                                    "signingCertSha256" to certSha,
                                )
                            )
                        }
                    }
                }
            }
    }

    override fun onRequestPermissionsResult(requestCode:Int, permissions:Array<out String>, grantResults:IntArray) {
        super.onRequestPermissionsResult(requestCode,permissions,grantResults)
        mobile?.onPermission(requestCode)
    }

    @Deprecated("Activity result managed by the Flutter host")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        mobile?.onResult(requestCode,resultCode==Activity.RESULT_OK)
        if (requestCode == 4631) {
            selectedDocument = if (resultCode == Activity.RESULT_OK) data?.data else null
            selectedAt = SystemClock.elapsedRealtime()
        }
    }

    private fun readDocument(uri: Uri): Pair<String, ByteArray> {
        check(uri.scheme == "content")
        val mime = contentResolver.getType(uri)
        check(mime in setOf("application/pdf", "image/jpeg", "image/png"))
        val output = DocumentBuffer()
        val buffer = ByteArray(8192)
        try {
            checkNotNull(contentResolver.openInputStream(uri)).use { input ->
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    check(output.size() + count <= 10 * 1024 * 1024)
                    output.write(buffer, 0, count)
                }
            }
            check(output.size() > 0)
            return checkNotNull(mime) to output.toByteArray()
        } finally {
            buffer.fill(0)
            output.clearBytes()
        }
    }

    // PdfRenderer owns the returned seekable descriptor after construction.
    private fun descriptor(bytes: ByteArray): ParcelFileDescriptor {
        if (Build.VERSION.SDK_INT >= 30) {
            val fd = Os.memfd_create("private-page", 0)
            try {
                var total = 0
                while (total < bytes.size) {
                    val wrote = Os.write(fd, bytes, total, bytes.size - total)
                    check(wrote > 0)
                    total += wrote
                }
                Os.lseek(fd, 0L, OsConstants.SEEK_SET)
                return ParcelFileDescriptor.dup(fd)
            } finally { Os.close(fd) }
        }
        // Older Android versions require a seekable descriptor. Remove the empty
        // directory entry before writing even one byte of the document.
        val file = File.createTempFile("aarogen-render-", ".tmp", cacheDir)
        try {
            FileOutputStream(file).use { output ->
                val fd = ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY)
                try {
                    check(file.delete())
                    output.write(bytes)
                    return fd
                } catch (exception: Exception) {
                    fd.close()
                    throw exception
                }
            }
        } finally {
            if (file.exists()) file.delete()
        }
    }

    private fun render(bytes: ByteArray, index: Int): Map<String, Any> {
        val fd = descriptor(bytes)
        val renderer = try { PdfRenderer(fd) } catch (e: Exception) {
            fd.close()
            throw e
        }
        renderer.use { document ->
            check(document.pageCount in 1..500 && index < document.pageCount)
            document.openPage(index).use { page ->
                check(page.width > 0 && page.height > 0)
                val scale = 1600.0 / maxOf(page.width, page.height)
                val width = (page.width * scale).roundToInt().coerceAtLeast(1)
                val height = (page.height * scale).roundToInt().coerceAtLeast(1)
                val bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
                try {
                    bitmap.eraseColor(Color.WHITE)
                    page.render(bitmap, null, null, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY)
                    val image = DocumentBuffer()
                    try {
                        check(bitmap.compress(Bitmap.CompressFormat.PNG, 100, image))
                        return mapOf("count" to document.pageCount, "image" to image.toByteArray())
                    } finally { image.clearBytes() }
                } finally {
                    bitmap.eraseColor(Color.WHITE)
                    bitmap.recycle()
                }
            }
        }
    }

    override fun onDestroy() {
        mobile?.dispose()
        selectedDocument = null
        pickerOwner = null
        documentExecutor.shutdown()
        pdfExecutor.shutdown()
        integrityExecutor.shutdown()
        super.onDestroy()
    }
}

