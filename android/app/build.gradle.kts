import java.util.Properties
import org.gradle.api.GradleException

plugins {
    alias(libs.plugins.android.application)
    // Compose compiler plugin (Kotlin itself is built into AGP 9+)
    alias(libs.plugins.kotlin.compose)
}

/**
 * Gradle does NOT read `local.properties` as project properties - the Android
 * plugin only looks in it for `sdk.dir`. So load it explicitly, otherwise a
 * `kidsGalaxyDebugServerHost` put there would be silently ignored.
 *
 * `local.properties` is gitignored. Copy `local.properties.example` and let
 * Android Studio write `sdk.dir` there.
 */
val localProperties =
    Properties().apply {
        val file = rootProject.file("local.properties")
        if (file.exists()) {
            file.inputStream().use { load(it) }
        }
    }

/**
 * Resolution order, most specific first:
 *
 *   1. -P on the command line, or gradle.properties
 *   2. the matching environment variable, when one is defined
 *   3. local.properties
 *   4. the default, but only when the caller supplied one
 *
 * Release builds pass no default for the server host or the certificate
 * password. A missing value fails the release task instead of compiling a
 * well-known placeholder into the APK.
 */
fun optionalSetting(
    name: String,
    envName: String? = null,
): String? {
    (project.findProperty(name) as String?)
        ?.trim()
        ?.takeIf { it.isNotEmpty() }
        ?.let { return it }
    if (envName != null) {
        System.getenv(envName)
            ?.trim()
            ?.takeIf { it.isNotEmpty() }
            ?.let { return it }
    }
    localProperties.getProperty(name)
        ?.trim()
        ?.takeIf { it.isNotEmpty() }
        ?.let { return it }
    return null
}

fun setting(
    name: String,
    default: String,
    envName: String? = null,
): String = optionalSetting(name, envName) ?: default

fun quoteBuildConfig(value: String): String =
    "\"" + value.replace("\\", "\\\\").replace("\"", "\\\"") + "\""

fun isReleaseTaskName(raw: String): Boolean {
    val name = raw.substringAfterLast(':')
    if (
        name.equals("build", ignoreCase = true) ||
        name.equals("assemble", ignoreCase = true) ||
        name.equals("bundle", ignoreCase = true)
    ) {
        return true
    }
    if (!name.contains("Release", ignoreCase = true)) {
        return false
    }
    return name.startsWith("assemble", ignoreCase = true) ||
        name.startsWith("bundle", ignoreCase = true) ||
        name.startsWith("package", ignoreCase = true) ||
        name.startsWith("install", ignoreCase = true) ||
        name.startsWith("sign", ignoreCase = true) ||
        name.contains("minify", ignoreCase = true)
}

/**
 * Debug / desk work. 10.0.2.2 is the emulator's fixed alias for the host
 * machine's loopback, so `docker compose up` at the repo root is reachable
 * with no configuration at all.
 *
 * On a physical tablet, set kidsGalaxyDebugServerHost to this machine's LAN
 * address in local.properties.
 */
val debugServerHost: String = setting("kidsGalaxyDebugServerHost", "10.0.2.2")
val httpPort: String = setting("kidsGalaxyHttpPort", "8000")
val httpsPort: String = setting("kidsGalaxyHttpsPort", "8443")

/**
 * Debug keeps a lab password so emulator builds work with no setup. Release
 * reads kidsGalaxyCertPassword or KIDS_GALAXY_CERT_PASSWORD and refuses to
 * fall back to that lab value.
 */
val debugCertPassword: String =
    setting("kidsGalaxyCertPassword", "KidsGalaxy", "KIDS_GALAXY_CERT_PASSWORD")

/**
 * A tablet gets this build by QR code, over a plain link. It must hold no ID card
 * and no password: the tablet asks the room for its own card when it is linked.
 */
val withoutCard: Boolean = optionalSetting("kidsGalaxyWithoutCard") == "true"
val releaseServerHost: String? =
    optionalSetting("kidsGalaxyServerHost") ?: "kids-galaxy.local".takeIf { withoutCard }
val releaseCertPassword: String? =
    optionalSetting("kidsGalaxyCertPassword", "KIDS_GALAXY_CERT_PASSWORD")

val keystorePropertiesFile = rootProject.file("keystore.properties")
val keystoreProperties = Properties()
if (keystorePropertiesFile.exists()) {
    keystorePropertiesFile.inputStream().use { keystoreProperties.load(it) }
}

gradle.taskGraph.whenReady {
    val buildingRelease =
        allTasks.any { task ->
            task.project.path == project.path && isReleaseTaskName(task.name)
        }
    if (!buildingRelease) {
        return@whenReady
    }

    val missing = mutableListOf<String>()
    if (releaseServerHost.isNullOrBlank()) {
        missing += "kidsGalaxyServerHost (-P, gradle.properties, or local.properties)"
    }
    if (releaseCertPassword.isNullOrBlank() && !withoutCard) {
        missing +=
            "kidsGalaxyCertPassword (-P / gradle.properties / local.properties) " +
            "or environment variable KIDS_GALAXY_CERT_PASSWORD"
    }
    if (!keystorePropertiesFile.exists()) {
        missing += "android/keystore.properties (release signing). " +
            "Run scripts/create_tablet_keystore.sh, or create an ephemeral " +
            "keystore for CI."
    } else {
        listOf("storeFile", "storePassword", "keyAlias", "keyPassword").forEach { key ->
            if (keystoreProperties.getProperty(key).isNullOrBlank()) {
                missing += "keystore.properties is missing $key"
            }
        }
        val storeFilePath = keystoreProperties.getProperty("storeFile")
        if (!storeFilePath.isNullOrBlank() && !rootProject.file(storeFilePath).exists()) {
            missing += "release keystore file '$storeFilePath' does not exist"
        }
    }
    if (missing.isNotEmpty()) {
        throw GradleException(
            "Release builds refuse silent defaults and unsigned APKs:\n" +
                missing.joinToString("\n") { " - $it" },
        )
    }
}

android {
    namespace = "com.kidsgalaxy"

    // Compose 1.13 (BOM 2026.12.00) requires compiling against API 37.1 or later.
    // compileSdk only controls which APIs are available at compile time; the
    // runtime behaviour opt-in is targetSdk, kept at 36 deliberately.
    compileSdk {
        version = release(37) {
            minorApiLevel = 1
        }
    }

    defaultConfig {
        applicationId = "com.kidsgalaxy"
        minSdk = 26
        targetSdk = 36
        versionCode = 3
        versionName = "1.2.0"

        buildConfigField("String", "CLIENT_CERT_PASSWORD", quoteBuildConfig(debugCertPassword))
    }

    if (keystorePropertiesFile.exists()) {
        signingConfigs {
            create("release") {
                storeFile = rootProject.file(keystoreProperties.getProperty("storeFile"))
                storePassword = keystoreProperties.getProperty("storePassword")
                keyAlias = keystoreProperties.getProperty("keyAlias")
                keyPassword = keystoreProperties.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        debug {
            // Lab / development: plain HTTP against the Docker stack or the Pi.
            buildConfigField("String", "SERVER_BASE_URL", "\"http://$debugServerHost:$httpPort/\"")
            buildConfigField("boolean", "USE_MTLS", "false")
        }
        release {
            // Field deployment: certificate-authenticated HTTPS (mTLS).
            // Host and password stay empty here only until the release-task
            // check above fails the build. They never fall back to the lab
            // defaults.
            val host = releaseServerHost ?: ""
            val password = if (withoutCard) "" else releaseCertPassword ?: ""
            buildConfigField("String", "SERVER_BASE_URL", quoteBuildConfig("https://$host:$httpsPort/"))
            buildConfigField("String", "CLIENT_CERT_PASSWORD", quoteBuildConfig(password))
            buildConfigField("boolean", "USE_MTLS", "true")
            if (keystorePropertiesFile.exists()) {
                signingConfig = signingConfigs.getByName("release")
            }

            isMinifyEnabled = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlin {
        compilerOptions {
            jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17)
        }
    }

    buildFeatures {
        compose = true
        // ApiClient reads BuildConfig.SERVER_BASE_URL / USE_MTLS /
        // CLIENT_CERT_PASSWORD / DEBUG, so this must stay enabled.
        buildConfig = true
    }

    // Sources live under src/{main,test}/kotlin rather than .../java.
    sourceSets {
        getByName("main") {
            java.srcDirs("src/main/kotlin")
            // The room scripts put the card of one tablet here, and nothing else.
            if (withoutCard) assets.setSrcDirs(emptyList<String>())
        }
        getByName("test") {
            java.srcDirs("src/test/kotlin")
            // Every module puts the pictures of its screens on a page in the same way.
            kotlin.srcDirs("../look/src/pictures/kotlin")
        }
    }

    testOptions {
        unitTests {
            isIncludeAndroidResources = true
            all {
                it.testLogging {
                    events("passed", "skipped", "failed")
                    // The log of a pull request says why, without a download.
                    exceptionFormat = org.gradle.api.tasks.testing.logging.TestExceptionFormat.FULL
                }
            }
        }
    }
}

dependencies {
    val composeBom = platform(libs.androidx.compose.bom)
    implementation(composeBom)

    implementation(project(":connection"))
    implementation(project(":look"))
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(libs.androidx.lifecycle.viewmodel.compose)

    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.graphics)
    implementation(libs.androidx.compose.ui.tooling.preview)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.compose.material.icons.core)

    implementation(libs.retrofit)
    implementation(libs.retrofit.converter.gson)
    implementation(platform(libs.okhttp.bom))
    implementation(libs.okhttp)
    implementation(libs.okhttp.logging)

    debugImplementation(libs.androidx.compose.ui.tooling)

    // JVM unit tests - the domain and presentation layers need no emulator.
    // Without these the four test sources under src/test/kotlin cannot compile.
    testImplementation(libs.junit)
    testImplementation(libs.kotlinx.coroutines.test)
    testImplementation(libs.robolectric)
    testImplementation(libs.androidx.test.core)
    testImplementation(composeBom)
    testImplementation(libs.androidx.compose.ui.test.junit4)
    debugImplementation(libs.androidx.compose.ui.test.manifest)
}
