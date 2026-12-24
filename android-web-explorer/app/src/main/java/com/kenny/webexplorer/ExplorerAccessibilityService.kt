package com.kenny.webexplorer

import android.accessibilityservice.AccessibilityService
import android.content.Intent
import android.graphics.PixelFormat
import android.os.Build
import android.view.Gravity
import android.view.WindowManager
import android.widget.Button
import android.view.accessibility.AccessibilityEvent

class ExplorerAccessibilityService : AccessibilityService() {
    private var manager: WindowManager? = null
    private var floating: Button? = null

    override fun onServiceConnected() {
        super.onServiceConnected()
        manager = getSystemService(WINDOW_SERVICE) as WindowManager
        val button = Button(this).apply {
            text = "WEB\nEXPLORER"
            setOnClickListener {
                packageManager.getLaunchIntentForPackage(packageName)?.let {
                    it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                    startActivity(it)
                }
            }
        }
        val type = if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY else WindowManager.LayoutParams.TYPE_PHONE
        val params = WindowManager.LayoutParams(150, 110, type, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT)
        params.gravity = Gravity.END or Gravity.CENTER_VERTICAL
        runCatching { manager?.addView(button, params); floating = button }
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) { }
    override fun onInterrupt() { }
    override fun onDestroy() {
        runCatching { floating?.let { manager?.removeView(it) } }
        floating = null
        super.onDestroy()
    }
}
