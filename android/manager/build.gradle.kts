import java.util.Properties
import org.gradle.api.GradleException

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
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
val releaseServerHost: String? = optionalSetting("kidsGalaxyServerHost")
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
    if (releaseCertPassword.isNullOrBlank()) {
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
    compileSdk = 37

    defaultConfig {
        applicationId = "com.kidsgalaxy.manager"
        minSdk = 26
        targetSdk = 36
        versionCode = 9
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
            buildConfigField("String", "SERVER_BASE_URL", "\"http://$debugServerHost:$httpPort/\"")
            buildConfigField("boolean", "USE_MTLS", "false")
        }
        release {
            val host = releaseServerHost ?: ""
            val password = releaseCertPassword ?: ""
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
        getByName("main") { java.srcDirs("src/main/kotlin") }
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2026.06.01")
    implementation(composeBom)

    implementation(project(":connection"))
    implementation("androidx.core:core-ktx:1.17.0")
    implementation("androidx.activity:activity-compose:1.13.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.11.0")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.11.0")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")

    implementation("com.squareup.retrofit2:retrofit:3.0.0")
    implementation("com.squareup.retrofit2:converter-gson:3.0.0")
    implementation(platform("com.squareup.okhttp3:okhttp-bom:5.4.0"))
    implementation("com.squareup.okhttp3:okhttp")
    implementation("com.squareup.okhttp3:logging-interceptor")

    implementation("io.coil-kt:coil-compose:2.7.0")

    debugImplementation("androidx.compose.ui:ui-tooling")
}
