import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.kotlin.serialization)
}

val localProps = Properties().apply {
    val f = rootProject.file("local.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}
// Only for local builds. CI builds are public, so they never carry a key.
val apiKey: String = localProps.getProperty("ANTHROPIC_API_KEY", "")

// art/sequences.json is the source of truth for frame order; copy it into the APK's assets.
val generatedAssets: File = layout.buildDirectory.dir("generated/warawaAssets").get().asFile
val copySequences by tasks.registering(Copy::class) {
    from(rootProject.file("art/sequences.json"))
    into(generatedAssets)
}

android {
    namespace = "com.nagiurrrr.warawa"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.nagiurrrr.warawa"
        minSdk = 31
        targetSdk = 35
        // CI sets GITHUB_RUN_NUMBER, so every build installs over the previous one.
        val run = System.getenv("GITHUB_RUN_NUMBER")?.toIntOrNull() ?: 1
        versionCode = run
        versionName = "0.1.$run"
        buildConfigField("String", "ANTHROPIC_API_KEY", "\"$apiKey\"")
    }

    // One fixed key for every build, so a new APK installs over the old one.
    // This key only protects updates of this sideloaded personal app; it is not secret.
    signingConfigs {
        create("warawa") {
            storeFile = file("warawa.keystore")
            storePassword = "android"
            keyAlias = "warawa"
            keyPassword = "android"
        }
    }

    buildTypes {
        debug {
            signingConfig = signingConfigs.getByName("warawa")
        }
        release {
            // Drawables are looked up by name from sequences.json, so nothing may be shrunk away.
            isMinifyEnabled = false
            isShrinkResources = false
            signingConfig = signingConfigs.getByName("warawa")
        }
    }

    sourceSets["main"].assets.srcDir(generatedAssets)

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures {
        compose = true
        buildConfig = true
    }
}

tasks.named("preBuild") { dependsOn(copySequences) }

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.activity.compose)
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.tooling.preview)
    implementation(libs.androidx.compose.material3)
    debugImplementation(libs.androidx.compose.ui.tooling)
    implementation(libs.androidx.work.runtime.ktx)
    implementation(libs.androidx.datastore.preferences)
    implementation(libs.kotlinx.serialization.json)
    implementation(libs.kotlinx.coroutines.android)
    implementation(libs.okhttp)
}
