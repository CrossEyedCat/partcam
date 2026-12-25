import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// secrets/android.properties: file, storePassword, alias, keyPassword. Without it the release build is not signed.
val key = Properties().apply { rootProject.file("../secrets/android.properties").takeIf { it.exists() }?.inputStream()?.use { load(it) } }

android {
    namespace = "partcam"
    compileSdk = 35
    defaultConfig {
        applicationId = "io.github.crosseyedcat.partcam"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        ndk { abiFilters += listOf("arm64-v8a", "armeabi-v7a", "x86_64") }
    }
    signingConfigs {
        if (key.isNotEmpty()) create("release") {
            storeFile = rootProject.file("../secrets/" + key.getProperty("file"))
            storePassword = key.getProperty("storePassword")
            keyAlias = key.getProperty("alias")
            keyPassword = key.getProperty("keyPassword")
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("release")
        }
    }
    // -PtestRelease runs the device tests against the release build
    if (project.hasProperty("testRelease")) testBuildType = "release"
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { compose = true }
    packaging { jniLibs.useLegacyPackaging = true } // smaller download
    dependenciesInfo { includeInApk = false; includeInBundle = false }
    sourceSets["main"].assets.srcDir(layout.buildDirectory.dir("sample"))
    sourceSets["test"].resources.srcDir("../../tests")
    androidResources { noCompress += "partcam" }
}

// the sample set and its photos live once in the repository, under web/sample
val sample by tasks.registering(Sync::class) {
    from("../../web/sample") { into("sample") }
    into(layout.buildDirectory.dir("sample"))
}
tasks.named("preBuild") { dependsOn(sample) }

dependencies {
    implementation(platform("androidx.compose:compose-bom:2025.05.01"))
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.9.0")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.9.0")
    implementation("androidx.exifinterface:exifinterface:1.4.1")
    implementation("androidx.camera:camera-camera2:1.4.2")
    implementation("androidx.camera:camera-lifecycle:1.4.2")
    implementation("androidx.camera:camera-view:1.4.2")
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.31.1")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20250517")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test.uiautomator:uiautomator:2.3.0")
}
