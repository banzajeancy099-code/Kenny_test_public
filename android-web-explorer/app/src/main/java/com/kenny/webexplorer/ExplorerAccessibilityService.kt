package com.kenny.webexplorer

import android.accessibilityservice.AccessibilityService
import android.app.AlertDialog
import android.content.Intent
import android.content.ClipData
import android.content.ClipboardManager
import android.graphics.PixelFormat
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.WindowManager
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import java.util.regex.Pattern

class ExplorerAccessibilityService : AccessibilityService() {
    companion object {
        const val ACTION_CAPTURE_CONTROLS = "com.kenny.webexplorer.CAPTURE_CONTROLS"
        @Volatile private var activeService: ExplorerAccessibilityService? = null
        fun updateFloatingProgress(done: Int, total: Int) {
            val service = activeService ?: return
            Handler(Looper.getMainLooper()).post {
                service.showingProgress = total > 0
                service.floating?.text = if (total > 0) "K\n$done/$total" else "K"
                service.floating?.contentDescription = if (total > 0) "Collecte Kenny : $done sur $total. Appuyer pour les commandes." else "Kenny : appuyer pour archiver cette page ou ce site."
            }
        }
    }
    private var manager: WindowManager? = null
    private var floating: Button? = null
    @Volatile private var showingProgress = false
    @Volatile private var currentChromeUrl: String = ""

    override fun onServiceConnected() {
        super.onServiceConnected()
        activeService = this
        manager = getSystemService(WINDOW_SERVICE) as WindowManager
        floating = Button(this).apply {
            text = "K"
            textSize = 20f
            contentDescription = "Kenny : appuyer pour archiver cette page ou ce site"
            setOnClickListener {
                if (showingProgress) sendBroadcast(Intent(ACTION_CAPTURE_CONTROLS).setPackage(packageName))
                else showCaptureConfirmation()
            }
        }
        val type = if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY else WindowManager.LayoutParams.TYPE_PHONE
        val params = WindowManager.LayoutParams(58, 58, type, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT)
        params.gravity = Gravity.END or Gravity.CENTER_VERTICAL
        runCatching { manager?.addView(floating, params) }
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event?.packageName?.toString() !in setOf("com.android.chrome", "com.kenny.browser")) return
        val root = rootInActiveWindow ?: return
        val found = findChromeAddress(root)
        if (found.isNotBlank()) {
            currentChromeUrl = found
            if (!showingProgress) { floating?.text = "K"; floating?.contentDescription = "Page détectée. Appuyer pour archiver." }
        }
    }

    private fun findChromeAddress(root: AccessibilityNodeInfo): String {
        val queue = ArrayDeque<AccessibilityNodeInfo>()
        queue.add(root)
        val urlPattern = Pattern.compile("^https?://[^\\s]+$", Pattern.CASE_INSENSITIVE)
        while (queue.isNotEmpty()) {
            val node = queue.removeFirst()
            val id = node.viewIdResourceName.orEmpty()
            val candidates = listOf(node.text?.toString().orEmpty(), node.contentDescription?.toString().orEmpty())
            if (id.endsWith(":id/url_bar") || id.endsWith(":id/url_bar_text")) {
                for (candidate in candidates) {
                    val value = candidate.trim()
                    if (urlPattern.matcher(value).matches()) return value
                    if (value.startsWith("www.", true)) return "https://$value"
                }
            }
            for (candidate in candidates) {
                val value = candidate.trim()
                if (value.startsWith("https://", true) && urlPattern.matcher(value).matches()) return value
            }
            for (i in 0 until node.childCount) node.getChild(i)?.let { queue.add(it) }
        }
        return ""
    }

    private fun showCaptureConfirmation() {
        val freshUrl = rootInActiveWindow?.let { findChromeAddress(it) }.orEmpty()
        val url = freshUrl.ifBlank { currentChromeUrl }
        if (url.isBlank()) {
            Toast.makeText(this, "URL non détectée. Affiche la barre d'adresse puis réessaie.", Toast.LENGTH_LONG).show()
            return
        }
        AlertDialog.Builder(this)
            .setTitle("Que souhaitez-vous télécharger ?")
            .setItems(arrayOf("Cette page uniquement", "Toutes les pages du site")) { _, which ->
                val mode = if (which == 0) "page" else "site"
                (getSystemService(CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("URL Kenny", url))
                val intent = Intent(this, MainActivity::class.java).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                    putExtra(MainActivity.EXTRA_START_URL, url)
                    putExtra(MainActivity.EXTRA_USER_APPROVED, true)
                    putExtra(MainActivity.EXTRA_CAPTURE_MODE, mode)
                }
                startActivity(intent)
            }
            .setNegativeButton("Annuler", null)
            .create().also { dialog ->
                dialog.setOnShowListener {
                    dialog.window?.setType(if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY else WindowManager.LayoutParams.TYPE_PHONE)
                }
                dialog.show()
            }
    }

    override fun onInterrupt() { }

    override fun onDestroy() {
        if (activeService === this) activeService = null
        runCatching { floating?.let { manager?.removeView(it) } }
        floating = null
        super.onDestroy()
    }
}
