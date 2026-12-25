pluginManagement {
    plugins {
        id("org.jetbrains.kotlin.jvm") version "2.0.21"
    }
    repositories {
        gradlePluginPortal()
        mavenCentral()
    }
}

rootProject.name = "kenny-captcha-intelligence"
dependencyResolutionManagement { repositories { mavenCentral() } }
