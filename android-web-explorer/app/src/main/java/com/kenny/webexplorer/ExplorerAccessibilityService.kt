package com.kenny.webexplorer

import android.accessibilityservice.AccessibilityService
import android.app.AlertDialog
import android.content.Intent
import android.graphics.PixelFormat
import android.os.Build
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
    private var manager: WindowManager? = null
    private var floating: Button? = null
    @Volatile private var currentChromeUrl: String = ""

    override fun onServiceConnected() {
        super.onServiceConnected()
        manager = getSystemService(WINDOW_SERVICE) as WindowManager
        floating = Button(this).apply {
            text = "KENNY\nPRÊT"
            contentDescription = "Kenny Web Explorer : appuyer pour proposer la collecte de la page Chrome"
            setOnClickListener { showCaptureConfirmation() }
        }
        val type = if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY else WindowManager.LayoutParams.TYPE_PHONE
        val params = WindowManager.LayoutParams(154, 112, type, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT)
        params.gravity = Gravity.END or Gravity.CENTER_VERTICAL
        runCatching { manager?.addView(floating, params) }
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event?.packageName?.toString() != "com.android.chrome") return
        val root = rootInActiveWindow ?: return
        val found = findChromeAddress(root)
        if (found.isNotBlank()) {
            currentChromeUrl = found
            floating?.text = "KENNY\nPAGE OK"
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
        val url = currentChromeUrl
        if (url.isBlank()) {
            Toast.makeText(this, "URL Chrome non détectée. Affiche la barre d'adresse puis réessaie.", Toast.LENGTH_LONG).show()
            return
        }
        val panel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(28, 20, 28, 20)
        }
        panel.addView(TextView(this).apply {
            text = "Autoriser Kenny à collecter les pages de ce site ?\n\n$url\n\nLa collecte sera limitée à cet hôte HTTPS."
            textSize = 16f
        })
        val accept = Button(this).apply { text = "Autoriser et continuer" }
        val cancel = Button(this).apply { text = "Annuler" }
        panel.addView(accept)
        panel.addView(cancel)
        val dialog = AlertDialog.Builder(this).setTitle("Confirmation de collecte").setView(panel).create()
        accept.setOnClickListener {
            dialog.dismiss()
            val intent = Intent(this, MainActivity::class.java).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                putExtra(MainActivity.EXTRA_START_URL, url)
                putExtra(MainActivity.EXTRA_USER_APPROVED, true)
            }
            startActivity(intent)
        }
        cancel.setOnClickListener { dialog.dismiss() }
        dialog.setOnShowListener {
            dialog.window?.setType(if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY else WindowManager.LayoutParams.TYPE_PHONE)
        }
        dialog.show()
    }

    override fun onInterrupt() { }

    override fun onDestroy() {
        runCatching { floating?.let { manager?.removeView(it) } }
        floating = null
        super.onDestroy()
    }
}
