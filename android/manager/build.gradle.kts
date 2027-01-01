import java.util.Properties
import org.gradle.api.GradleException

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
}

val localProperties =
    Properties().apply {
        val file = rootProject.file("local.properties")
        if (file.exists()) {
            file.inputStream().use { load(it) }
        }
    }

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

val debugServerHost: String = setting("kidsGalaxyDebugServerHost", "10.0.2.2")
val httpPort: String = setting("kidsGalaxyHttpPort", "8000")
val httpsPort: String = setting("kidsGalaxyHttpsPort", "8443")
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
    namespace = "com.kidsgalaxy.manager"
    compileSdk {
        version = release(37) {
            minorApiLevel = 1
        }
    }

    defaultConfig {
        applicationId = "com.kidsgalaxy.manager"
        minSdk = 26
        targetSdk = 36
        versionCode = 10700
        versionName = "1.7.0"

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
            buildConfigField("String", "SERVER_BASE_URL", "\"http://$debugServerHost:$httpPort/\"")
            buildConfigField("boolean", "USE_MTLS", "false")
        }
        release {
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
        buildConfig = true
    }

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
    implementation(libs.androidx.compose.ui.tooling.preview)
    implementation(libs.androidx.compose.material3)

    implementation(libs.retrofit)
    implementation(libs.retrofit.converter.gson)
    implementation(platform(libs.okhttp.bom))
    implementation(libs.okhttp)
    implementation(libs.okhttp.logging)

    debugImplementation(libs.androidx.compose.ui.tooling)

    testImplementation(libs.junit)
    testImplementation(libs.kotlinx.coroutines.test)
    testImplementation(libs.robolectric)
    testImplementation(libs.androidx.test.core)
    testImplementation(composeBom)
    testImplementation(libs.androidx.compose.ui.test.junit4)
    debugImplementation(libs.androidx.compose.ui.test.manifest)
}
