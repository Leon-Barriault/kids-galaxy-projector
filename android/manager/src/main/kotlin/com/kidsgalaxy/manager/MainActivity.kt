package com.kidsgalaxy.manager

import android.content.Context
import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.res.stringResource
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.repeatOnLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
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
import com.kidsgalaxy.look.GalaxyTheme
import com.kidsgalaxy.manager.data.ApiFactory
import com.kidsgalaxy.manager.ui.ManagerTools
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import java.net.URI

/** As often as the manager page on the computer looks. */
private const val LOOK_EVERY_MILLIS = 4_000L

class MainActivity : ComponentActivity() {
    override fun attachBaseContext(newBase: Context) {
        val language = SharedPreferencesUiLanguageStore(newBase).load()
        super.attachBaseContext(newBase.withUiLanguage(language))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // The night is dark behind the bars, so their signs are light.
        val clearBar = SystemBarStyle.dark(Color.TRANSPARENT)
        enableEdgeToEdge(statusBarStyle = clearBar, navigationBarStyle = clearBar)
        setContent {
            GalaxyTheme { Manager() }
        }
    }

    @Composable
    private fun Manager() {
        val store = remember { SharedPreferencesGalaxyTargetStore(this) }
        val defaultGalaxyName = stringResource(R.string.default_galaxy_name)
        val defaultTarget =
            remember(defaultGalaxyName) {
                GalaxyTarget.create(defaultGalaxyName, BuildConfig.SERVER_BASE_URL)
            }
        var galaxy by remember { mutableStateOf(store.load(defaultTarget)) }
        var isPickingGalaxy by remember { mutableStateOf(false) }
        val fallbackScheme = remember { URI(BuildConfig.SERVER_BASE_URL).scheme ?: "http" }
        val httpClient = remember { ApiFactory.httpClient(this) }
        val useGalaxy = { target: GalaxyTarget ->
            store.save(target)
            galaxy = target
        }
        GalaxyAutoReconnect(
            current = galaxy,
            fallbackScheme = fallbackScheme,
            httpClient = httpClient,
            onUpdated = useGalaxy,
        )

        val hasCard = remember { !BuildConfig.USE_MTLS || MutualTls.hasIdentity(this, "manager.p12") }
        LinkedTablet(
            expectedRole = "manager",
            hasCard = hasCard,
            baseUrl = galaxy.baseUrl,
            check = {
                if (BuildConfig.USE_MTLS) {
                    SessionClient.check(httpClient, galaxy.baseUrl, deviceName())
                } else {
                    LinkCheck.FINE
                }
            },
            onLinked = ::startWithTheNewCard,
        ) { link ->
            Tools(
                galaxy = galaxy,
                onConfigureGalaxy = { isPickingGalaxy = true },
                onRefused = link.onRefused,
                onNoAnswer = link.onNoAnswer,
            )

            if (isPickingGalaxy) {
                GalaxyPickerDialog(
                    current = galaxy,
                    fallbackScheme = fallbackScheme,
                    httpClient = httpClient,
                    title = stringResource(R.string.choose_managed_galaxy),
                    confirmAddressLabel = stringResource(R.string.manage_this_address),
                    onSelect = { target ->
                        useGalaxy(target)
                        isPickingGalaxy = false
                    },
                    onDismiss = { isPickingGalaxy = false },
                    onLinkAgain =
                        {
                            isPickingGalaxy = false
                            link.onLinkAgain()
                        }.takeIf { BuildConfig.USE_MTLS },
                )
            }
        }
    }

    /** The tools still hold the former card, so they start again as well. */
    private fun startWithTheNewCard() {
        viewModelStore.clear()
        recreate()
    }

    /** The tools for one galaxy. They look at the room by themselves while someone can see them. */
    @Composable
    private fun Tools(
        galaxy: GalaxyTarget,
        onConfigureGalaxy: () -> Unit,
        onRefused: () -> Unit,
        onNoAnswer: () -> Unit,
    ) {
        val languageStore = remember { SharedPreferencesUiLanguageStore(this) }
        val language = remember { languageStore.load() }
        val managerViewModel: ManagerViewModel =
            viewModel(
                key = "manager:${galaxy.baseUrl}",
                factory = ManagerViewModel.factory(context = this, baseUrl = galaxy.baseUrl),
            )
        val tabletsViewModel: TabletsViewModel =
            viewModel(
                key = "tablets:${galaxy.baseUrl}",
                factory = TabletsViewModel.factory(context = this, baseUrl = galaxy.baseUrl),
            )
        LaunchedEffect(managerViewModel, tabletsViewModel) {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                launch {
                    while (true) {
                        tabletsViewModel.watchForTablets()
                        delay(LOOK_EVERY_MILLIS)
                    }
                }
                while (true) {
                    managerViewModel.look()
                    if (managerViewModel.uiState.value.lookError == ManagerError.Network) onNoAnswer()
                    tabletsViewModel.look()
                    delay(LOOK_EVERY_MILLIS)
                }
            }
        }
        LaunchedEffect(managerViewModel) {
            managerViewModel.uiState.first { it.isRefused }
            onRefused()
        }
        ManagerTools(
            viewModel = managerViewModel,
            tabletsViewModel = tabletsViewModel,
            galaxy = galaxy,
            language = language,
            onToggleLanguage = {
                languageStore.save(language.toggled())
                recreate()
            },
            onConfigureGalaxy = onConfigureGalaxy,
        )
    }
}
