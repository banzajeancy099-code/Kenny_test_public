package com.kenny.browser

import android.accessibilityservice.AccessibilityService
import android.graphics.PixelFormat
import android.content.res.ColorStateList
import android.graphics.Color
import android.os.Build
import android.view.Gravity
import android.view.WindowManager
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import android.widget.Button
import android.widget.Toast
import java.util.regex.Pattern

class KennyFloatingService : AccessibilityService() {
    companion object {
        const val ACTION_CAPTURE_REQUEST = "com.kenny.browser.ACTION_CAPTURE_REQUEST"
        const val ACTION_CAPTURE_CONTROLS = "com.kenny.browser.ACTION_CAPTURE_CONTROLS"
        @Volatile private var active: KennyFloatingService? = null
        fun updateProgress(done: Int, total: Int) {
            val service = active ?: return
            service.runOnMain {
                service.progressActive = total > 0
                service.floating?.text = if (total > 0) "K\\n$done/$total" else "K"
                service.floating?.contentDescription = if (total > 0) "Collecte : $done/$total. Appuyer pour les commandes." else "Appuyer pour démarrer Kenny."
            }
        }
    }

    private var manager: WindowManager? = null
    private var floating: Button? = null
    @Volatile private var progressActive = false
    @Volatile private var currentUrl = ""

    private fun runOnMain(block: () -> Unit) {
        android.os.Handler(mainLooper).post(block)
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        active = this
        manager = getSystemService(WINDOW_SERVICE) as WindowManager
        floating = Button(this).apply {
            text = "K"
            textSize = 12f
            setTextColor(Color.WHITE)
            backgroundTintList = ColorStateList.valueOf(Color.rgb(25, 118, 210))
            contentDescription = "Kenny : démarrer l'archivage de la page"
            setOnClickListener {
                if (progressActive) {
                    sendBroadcast(android.content.Intent(ACTION_CAPTURE_CONTROLS).setPackage(packageName))
                } else {
                    val url = currentUrl
                    if (url.isBlank()) {
                        Toast.makeText(this@KennyFloatingService, "Ouvre une page dans Kenny Browser puis réessaie.", Toast.LENGTH_LONG).show()
                    } else {
                        sendBroadcast(android.content.Intent(ACTION_CAPTURE_REQUEST).setPackage(packageName).putExtra("url", url))
                    }
                }
            }
        }
        val type = if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY else WindowManager.LayoutParams.TYPE_PHONE
        val params = WindowManager.LayoutParams(58, 58, type, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT)
        params.gravity = Gravity.END or Gravity.CENTER_VERTICAL
        runCatching { manager?.addView(floating, params) }
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event?.packageName?.toString() != packageName) return
        val root = rootInActiveWindow ?: return
        val found = findAddress(root)
        if (found.isNotBlank()) {
            currentUrl = found
            if (!progressActive) {
                floating?.text = "K"
                floating?.contentDescription = "Page détectée. Appuyer pour archiver."
            }
        }
    }

    private fun findAddress(root: AccessibilityNodeInfo): String {
        val nodes = ArrayDeque<AccessibilityNodeInfo>()
        nodes.add(root)
        val pattern = Pattern.compile("^https?://[^\\s]+$", Pattern.CASE_INSENSITIVE)
        while (nodes.isNotEmpty()) {
            val node = nodes.removeFirst()
            val id = node.viewIdResourceName.orEmpty()
            val candidates = listOf(node.text?.toString().orEmpty(), node.contentDescription?.toString().orEmpty())
            if (id.endsWith(":id/address") || id.endsWith(":id/url_bar") || id.endsWith(":id/address_bar")) {
                candidates.forEach { value ->
                    val clean = value.trim()
                    if (pattern.matcher(clean).matches()) return clean
                }
            }
            candidates.forEach { value ->
                val clean = value.trim()
                if (clean.startsWith("https://", true) && pattern.matcher(clean).matches()) return clean
            }
            for (i in 0 until node.childCount) node.getChild(i)?.let(nodes::add)
        }
        return ""
    }

    override fun onInterrupt() {}

    override fun onDestroy() {
        if (active === this) active = null
        runCatching { floating?.let { manager?.removeView(it) } }
        floating = null
        super.onDestroy()
    }
}