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
import com.kidsgalaxy.connection.LinkCheck
import com.kidsgalaxy.connection.LinkedTablet
import com.kidsgalaxy.connection.MutualTls
import com.kidsgalaxy.connection.SessionClient
import com.kidsgalaxy.connection.SharedPreferencesGalaxyTargetStore
import com.kidsgalaxy.connection.SharedPreferencesUiLanguageStore
import com.kidsgalaxy.connection.deviceName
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

                val hasCard =
                    remember { !BuildConfig.USE_MTLS || MutualTls.hasIdentity(this, "client.p12") }
                LinkedTablet(
                    expectedRole = "kid",
                    hasCard = hasCard,
                    baseUrl = selectedGalaxy.baseUrl,
                    check = {
                        if (BuildConfig.USE_MTLS) {
                            SessionClient.check(reconnectClient, selectedGalaxy.baseUrl, deviceName())
                        } else {
                            LinkCheck.FINE
                        }
                    },
                    onLinked = ::startWithTheNewCard,
                ) { link ->
                    PlanetDrawerScreen(
                        galaxy = selectedGalaxy,
                        language = language,
                        onConfigureGalaxy = { showGalaxyPicker = true },
                        onToggleLanguage = {
                            languageStore.save(language.toggled())
                            recreate()
                        },
                        onNotLinked = link.onRefused,
                        onNoAnswer = link.onNoAnswer,
                    )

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
                            onLinkAgain =
                                {
                                    showGalaxyPicker = false
                                    link.onLinkAgain()
                                }.takeIf { BuildConfig.USE_MTLS },
                        )
                    }
                }
            }
        }
    }

    /** The drawing screen still holds the former card, so it starts again as well. */
    private fun startWithTheNewCard() {
        viewModelStore.clear()
        recreate()
    }

    override fun onResume() {
        super.onResume()
        KioskEnforcer.apply(this)
    }
}
