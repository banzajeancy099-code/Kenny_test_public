plugins {
    kotlin("jvm") version "2.0.21"
    application
}


kotlin { jvmToolchain(17) }

application {
    mainClass.set("com.kenny.captcha.CaptchaIntelligenceSmokeTestKt")
}
