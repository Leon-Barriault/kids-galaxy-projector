pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        // GitHub-hosted CI runners sometimes get HTTP 429 from Maven Central.
        // The Google mirror serves the same artifacts and is the fallback path.
        maven {
            name = "Google Maven Central mirror"
            url = uri("https://maven-central.storage-download.googleapis.com/maven2/")
        }
        mavenCentral()
    }
}

rootProject.name = "KidsGalaxy"
include(":connection")
include(":look")
include(":app")
include(":manager")
