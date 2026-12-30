package com.kenny.browser.bridge

/**
 * Local protocol boundary for the future Kenny ↔ ChatGPT relay.
 *
 * This class deliberately contains no network client and cannot access WebView cookies,
 * MEGA credentials, or account state. A transport must call validate() before dispatch.
 */
enum class BridgeCommand(val capability: String, val requiresUserApproval: Boolean = false) {
    PING("status"),
    LIST_FOLDER("files.read"),
    SEARCH_FILES("files.read"),
    GET_FILE_METADATA("files.read"),
    REQUEST_DOWNLOAD("files.export", requiresUserApproval = true),
    NAVIGATE("browser.navigate"),
    OPEN_TAB("browser.tabs"),
    LIST_TABS("browser.tabs"),
    GET_PAGE_INFO("browser.read"),
    READ_PAGE("browser.read"),
    CLICK_LINK("browser.interact", requiresUserApproval = true),
    START_CAPTURE("browser.capture", requiresUserApproval = true),
    STOP_CAPTURE("browser.capture")
}

data class BridgeRequest(
    val requestId: String,
    val command: String,
    val folderPath: String = "/",
    val query: String = "",
    val createdAtEpochMs: Long,
    val expiresAtEpochMs: Long
)

data class BridgeGrant(
    val capabilities: Set<String>,
    val allowedRoot: String = "/"
)

data class BridgeValidation(
    val accepted: Boolean,
    val reason: String? = null,
    val command: BridgeCommand? = null,
    val requiresUserApproval: Boolean = false,
    val normalizedFolderPath: String? = null
)

/**
 * Fail-closed validation for untrusted relay requests.
 * No file operation should run unless this returns accepted=true.
 */
object BridgeRequestValidator {
    const val MAX_REQUEST_ID_LENGTH = 96
    const val MAX_QUERY_LENGTH = 256
    const val MAX_COMMAND_ARGUMENT_LENGTH = 2048
    const val MAX_PATH_LENGTH = 1024
    const val MAX_TTL_MS = 60_000L
    private const val CLOCK_SKEW_MS = 30_000L

    fun validate(
        request: BridgeRequest,
        grant: BridgeGrant,
        nowEpochMs: Long = System.currentTimeMillis()
    ): BridgeValidation {
        if (request.requestId.isBlank() || request.requestId.length > MAX_REQUEST_ID_LENGTH ||
            !request.requestId.matches(Regex("[A-Za-z0-9_-]+"))
        ) return reject("Invalid request identifier")

        if (request.command.length > 48) return reject("Command too long")
        val command = BridgeCommand.values().firstOrNull { it.name == request.command }
            ?: return reject("Command not allowlisted")

        if (request.createdAtEpochMs > nowEpochMs + CLOCK_SKEW_MS) {
            return reject("Request timestamp is in the future")
        }
        if (request.expiresAtEpochMs <= nowEpochMs) return reject("Request expired")
        if (request.expiresAtEpochMs <= request.createdAtEpochMs ||
            request.expiresAtEpochMs - request.createdAtEpochMs > MAX_TTL_MS
        ) return reject("Invalid request lifetime")

        if (request.query.length > MAX_COMMAND_ARGUMENT_LENGTH) return reject("Command argument too long")
        if (command == BridgeCommand.SEARCH_FILES && request.query.length > MAX_QUERY_LENGTH) return reject("Search query too long")
        if (request.folderPath.length > MAX_PATH_LENGTH) return reject("Path too long")
        if (command.capability !in grant.capabilities) return reject("Capability not granted")

        val normalizedPath = normalizePath(request.folderPath) ?: return reject("Unsafe folder path")
        val normalizedRoot = normalizePath(grant.allowedRoot) ?: return reject("Invalid granted root")
        if (!isWithinRoot(normalizedPath, normalizedRoot)) return reject("Path outside granted root")

        val requiresArgument = command in setOf(
            BridgeCommand.SEARCH_FILES,
            BridgeCommand.NAVIGATE,
            BridgeCommand.OPEN_TAB,
            BridgeCommand.CLICK_LINK,
            BridgeCommand.START_CAPTURE
        )
        if (requiresArgument && request.query.isBlank()) return reject("Command argument is required")
        if (!requiresArgument && request.query.isNotEmpty()) return reject("Unexpected command argument")

        return BridgeValidation(
            accepted = true,
            command = command,
            requiresUserApproval = command.requiresUserApproval,
            normalizedFolderPath = normalizedPath
        )
    }

    private fun normalizePath(path: String): String? {
        if (path.isBlank() || !path.startsWith("/") || path.contains('\\') ||
            path.contains('\u0000') || path.any { it.code < 0x20 }
        ) return null

        val segments = path.split('/').filter { it.isNotEmpty() }
        if (segments.any { it == "." || it == ".." }) return null
        if (segments.any { it.length > 255 }) return null
        return if (segments.isEmpty()) "/" else "/" + segments.joinToString("/")
    }

    private fun isWithinRoot(path: String, root: String): Boolean {
        if (root == "/") return path.startsWith("/")
        return path == root || path.startsWith("$root/")
    }

    private fun reject(reason: String) = BridgeValidation(
        accepted = false,
        reason = reason
    )
}
