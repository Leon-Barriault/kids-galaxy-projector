package com.kidsgalaxy

import android.content.Context
import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.res.stringResource
import com.kidsgalaxy.connection.GalaxyAutoReconnect
import com.kidsgalaxy.connection.GalaxyPickerDialog
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.MutualTls
import com.kidsgalaxy.connection.SharedPreferencesGalaxyTargetStore
import com.kidsgalaxy.connection.SharedPreferencesUiLanguageStore
import com.kidsgalaxy.connection.TabletEnrollmentFlow
import com.kidsgalaxy.connection.withUiLanguage
import com.kidsgalaxy.data.remote.ApiClient
import com.kidsgalaxy.kiosk.KioskEnforcer
import com.kidsgalaxy.look.GalaxyTheme
import com.kidsgalaxy.ui.PlanetDrawerScreen
import java.net.URI

/** Single-screen kiosk activity with persistent galaxy and language targets. */
class MainActivity : ComponentActivity() {
    override fun attachBaseContext(newBase: Context) {
        val language = SharedPreferencesUiLanguageStore(newBase).load()
        super.attachBaseContext(newBase.withUiLanguage(language))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // The sky is dark behind the bars, so their signs are light.
        val clearBar = SystemBarStyle.dark(Color.TRANSPARENT)
        enableEdgeToEdge(statusBarStyle = clearBar, navigationBarStyle = clearBar)
        KioskEnforcer.apply(this)

        setContent {
            GalaxyTheme {
                val store = remember { SharedPreferencesGalaxyTargetStore(this) }
                val languageStore = remember { SharedPreferencesUiLanguageStore(this) }
                val language = remember { languageStore.load() }
                val defaultGalaxyName = stringResource(R.string.default_galaxy_name)
                val defaultTarget =
                    remember(defaultGalaxyName) {
                        GalaxyTarget.create(defaultGalaxyName, BuildConfig.SERVER_BASE_URL)
                    }
                var selectedGalaxy by remember { mutableStateOf(store.load(defaultTarget)) }
                var showGalaxyPicker by remember { mutableStateOf(false) }
                val fallbackScheme =
                    remember { URI(BuildConfig.SERVER_BASE_URL).scheme ?: "http" }
                val reconnectClient = remember { ApiClient.httpClient(this) }
                GalaxyAutoReconnect(
                    current = selectedGalaxy,
                    fallbackScheme = fallbackScheme,
                    httpClient = reconnectClient,
                    onUpdated = { target ->
                        store.save(target)
                        selectedGalaxy = target
                    },
                )

                val needsEnrollment =
                    BuildConfig.USE_MTLS &&
                        !MutualTls.hasIdentity(this, "client.p12")
                var enrolled by remember { mutableStateOf(!needsEnrollment) }
                var removed by remember { mutableStateOf(false) }
                androidx.compose.runtime.LaunchedEffect(enrolled, selectedGalaxy.baseUrl) {
                    if (enrolled && BuildConfig.USE_MTLS) {
                        removed =
                            kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
                                com.kidsgalaxy.connection.SessionClient.isRemoved(
                                    reconnectClient,
                                    selectedGalaxy.baseUrl,
                                )
                            }
                    }
                }
                if (!enrolled || removed) {
                    TabletEnrollmentFlow(
                        expectedRole = "kid",
                        removed = removed,
                        onLinked = {
                            enrolled = true
                            removed = false
                            recreate()
                        },
                    )
                } else {
                    PlanetDrawerScreen(
                        galaxy = selectedGalaxy,
                        language = language,
                        onConfigureGalaxy = { showGalaxyPicker = true },
                        onToggleLanguage = {
                            languageStore.save(language.toggled())
                            recreate()
                        },
                    )
                }

                if (showGalaxyPicker) {
                    val pickerClient = remember { ApiClient.httpClient(this) }
                    GalaxyPickerDialog(
                        current = selectedGalaxy,
                        fallbackScheme = fallbackScheme,
                        httpClient = pickerClient,
                        title = stringResource(R.string.choose_galaxy),
                        confirmAddressLabel = stringResource(R.string.use_this_address),
                        onSelect = { target ->
                            store.save(target)
                            selectedGalaxy = target
                            showGalaxyPicker = false
                        },
                        onDismiss = { showGalaxyPicker = false },
                    )
                }
            }
        }
    }

    override fun onResume() {
        super.onResume()
        KioskEnforcer.apply(this)
    }
}
