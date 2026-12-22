# Keep Retrofit, Gson, and the kid tablet transport types that R8 would
# otherwise strip or rename. The previous rule named com.kidsgalaxy.network,
# which is not a package in this app.

-keepattributes Signature
-keepattributes *Annotation*
-keepattributes InnerClasses
-keepattributes EnclosingMethod
-keepattributes RuntimeVisibleAnnotations
-keepattributes RuntimeVisibleParameterAnnotations
-keepattributes AnnotationDefault

-keep class com.kidsgalaxy.BuildConfig { *; }
-keep class com.kidsgalaxy.data.remote.** { *; }
-keep class com.kidsgalaxy.connection.** { *; }

-keepclassmembers class * {
    @com.google.gson.annotations.SerializedName <fields>;
}

-keepclassmembers,allowshrinking,allowobfuscation interface * {
    @retrofit2.http.* <methods>;
}

-if interface * { @retrofit2.http.* <methods>; }
-keep,allowobfuscation interface <1>

-dontwarn okhttp3.**
-dontwarn okio.**
-dontwarn retrofit2.**
-dontwarn javax.annotation.**
