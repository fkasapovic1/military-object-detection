plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
}

android {
    namespace = "ba.unsa.etf.detection"
    compileSdk = 36

    defaultConfig {
        applicationId = "ba.unsa.etf.detection"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "0.1"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }
    buildTypes {
        release {
            // The debug key is enough for installing on our own phone; the app is not published.
            signingConfig = signingConfigs.getByName("debug")
        }
    }
    testBuildType = "release" // debug builds run slower, so they are not used for measuring
    androidResources {
        noCompress += "tflite" // the model is memory-mapped
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

kotlin {
    jvmToolchain(17)
}

dependencies {
    implementation(libs.androidx.core)
    implementation(libs.androidx.activity)
    implementation(libs.camera.camera2)
    implementation(libs.camera.lifecycle)
    implementation(libs.camera.view)
    implementation(libs.litert.api)
    implementation(libs.litert.gpu)
    testImplementation(libs.junit)
    androidTestImplementation(libs.junit)
    androidTestImplementation(libs.androidx.test.runner)
}
