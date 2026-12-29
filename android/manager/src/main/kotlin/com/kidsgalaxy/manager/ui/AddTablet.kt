package com.kidsgalaxy.manager.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.wrapContentHeight
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.keepScreenOn
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.GoldButton
import com.kidsgalaxy.look.QuietButton
import com.kidsgalaxy.manager.AddStep
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.Sharing
import com.kidsgalaxy.manager.SharingState
import com.kidsgalaxy.manager.StepTrouble
import com.kidsgalaxy.manager.TabletsUiState
import com.kidsgalaxy.manager.TabletsViewModel
import com.kidsgalaxy.manager.data.AppLinkDto
import com.kidsgalaxy.manager.data.SharedAppDto
import kotlin.math.roundToInt

/** The name that the hotspot scripts and the guides use. */
private const val USUAL_WIFI = "KidsGalaxy"

private const val MEGABYTE = 1_000_000.0

private val CardShape = RoundedCornerShape(26.dp)

/**
 * Everything for a new tablet or phone: the Wi-Fi, the app, and the link to the room. The screen
 * stays on while a code counts its time, because the adult is busy with the new tablet.
 */
@Composable
internal fun AddTablet(
    layout: ManagerLayout,
    role: String,
    sharing: SharingState,
    state: TabletsUiState,
    viewModel: TabletsViewModel,
) {
    KeepOutOfScreenshots()
    OneColumn(layout, maxWidth = 1120.dp) {
        ScreenTitle(layout, stringResource(R.string.tablets_add))
        Hint(stringResource(R.string.add_tablet_why))
        Choice(
            question = stringResource(R.string.add_tablet_choose_title),
            answers =
                listOf(
                    "kid" to stringResource(R.string.device_kid),
                    "manager" to stringResource(R.string.device_manager),
                ),
            chosen = role,
            onChoose = viewModel::addTabletFor,
        )
        // An older room cannot share an app, but it links a tablet that has one.
        val steps = if (sharing.app == null) listOf(AddStep.LINK) else AddStep.entries
        if (sharing.hasLooked) {
            StepCards(layout, steps) { step, number, modifier ->
                when (step) {
                    AddStep.WIFI -> WifiStep(number, sharing, viewModel.sharing, modifier)
                    AddStep.APP -> AppStep(number, sharing, viewModel.sharing, modifier)
                    AddStep.LINK -> LinkStep(number, state, viewModel::secondsLeft, { viewModel.mint(role) }, modifier)
                }
            }
        } else {
            CircularProgressIndicator()
        }
        SmallButton(stringResource(R.string.back_to_tablets), onClick = viewModel::backToList)
    }
}

/** The cards of a row are as tall as the tallest one. */
@Composable
private fun StepCards(
    layout: ManagerLayout,
    steps: List<AddStep>,
    card: @Composable (step: AddStep, number: Int, modifier: Modifier) -> Unit,
) {
    val perRow = layout.stepsInARow
    steps.chunked(perRow).forEachIndexed { index, row ->
        Row(
            horizontalArrangement = Arrangement.spacedBy(14.dp),
            modifier = Modifier.fillMaxWidth().height(IntrinsicSize.Max),
        ) {
            row.forEachIndexed { place, step ->
                card(step, index * perRow + place + 1, Modifier.weight(1f).fillMaxHeight())
            }
            repeat(perRow - row.size) { Spacer(Modifier.weight(1f)) }
        }
    }
}

@Composable
private fun StepCard(
    number: Int,
    title: String,
    isOn: Boolean,
    modifier: Modifier,
    content: @Composable ColumnScope.() -> Unit,
) {
    Column(
        verticalArrangement = Arrangement.spacedBy(12.dp),
        modifier =
            modifier
                .background(if (isOn) GalaxyColors.raised else GalaxyColors.panel, CardShape)
                .then(if (isOn) Modifier.border(2.dp, GalaxyColors.gold, CardShape) else Modifier)
                .padding(18.dp),
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text(
                text = number.toString(),
                style = MaterialTheme.typography.titleMedium,
                color = GalaxyColors.onGold,
                textAlign = TextAlign.Center,
                modifier =
                    Modifier
                        .size(34.dp)
                        .background(GalaxyColors.gold, CircleShape)
                        .wrapContentHeight()
                        .clearAndSetSemantics {},
            )
            PanelTitle(title)
        }
        content()
    }
}

@Composable
private fun WifiStep(
    number: Int,
    state: SharingState,
    sharing: Sharing,
    modifier: Modifier,
) {
    StepCard(number, stringResource(R.string.step_wifi), isOn = false, modifier) {
        val wifi = state.wifi
        if (wifi == null || state.isTypingWifi) {
            WifiForm(wifi?.name ?: USUAL_WIFI, state.isBusy, onRemember = sharing::rememberWifi)
            Trouble(state.trouble, AddStep.WIFI)
        } else {
            CodePicture(
                pngBase64 = wifi.qrPngBase64,
                description = stringResource(R.string.wifi_code),
                modifier = Modifier.align(Alignment.CenterHorizontally),
            )
            Hint(stringResource(R.string.step_wifi_scan))
            Foot {
                Text(text = wifi.name, style = MaterialTheme.typography.titleSmall)
                SmallButton(stringResource(R.string.wifi_change), onClick = sharing::typeWifi)
            }
        }
    }
}

/** An adult types the Wi-Fi once. The room remembers it for the next tablet. */
@Composable
private fun WifiForm(
    name: String,
    isBusy: Boolean,
    onRemember: (name: String, password: String) -> Unit,
) {
    var typedName by remember(name) { mutableStateOf(name) }
    var password by remember { mutableStateOf("") }
    val send = { onRemember(typedName, password) }
    Hint(stringResource(R.string.step_wifi_type))
    WifiField(
        words = stringResource(R.string.wifi_name),
        value = typedName,
        onChange = { typedName = it },
        imeAction = ImeAction.Next,
    )
    WifiField(
        words = stringResource(R.string.wifi_password),
        value = password,
        onChange = { password = it },
        imeAction = ImeAction.Done,
        onDone = send,
    )
    MainButton(stringResource(R.string.show_code), isBusy, onClick = send)
}

/** Nothing corrects what is typed here, and the adult sees it. */
@Composable
private fun WifiField(
    words: String,
    value: String,
    onChange: (String) -> Unit,
    imeAction: ImeAction,
    onDone: () -> Unit = {},
) {
    OutlinedTextField(
        value = value,
        onValueChange = onChange,
        label = { Text(words) },
        singleLine = true,
        keyboardOptions =
            KeyboardOptions(
                capitalization = KeyboardCapitalization.None,
                autoCorrectEnabled = false,
                imeAction = imeAction,
            ),
        keyboardActions = KeyboardActions(onDone = { onDone() }),
        modifier = Modifier.fillMaxWidth(),
    )
}

@Composable
private fun AppStep(
    number: Int,
    state: SharingState,
    sharing: Sharing,
    modifier: Modifier,
) {
    val app = state.app ?: return
    val link = state.link
    StepCard(number, stringResource(R.string.step_app), isOn = link != null, modifier) {
        when {
            app.problem != null -> Sentence(app.problem, GalaxyColors.warning)
            link != null -> OpenLink(link, state.downloads, sharing)
            else -> {
                EmptyCode(stringResource(R.string.app_share), state.isBusy, onClick = sharing::shareApp)
                Hint(stringResource(R.string.step_app_why))
                Hint(appFacts(app))
                if (state.wasClosed) GoodNews(stringResource(R.string.app_closed))
            }
        }
        Trouble(state.trouble, AddStep.APP)
    }
}

/** The code of an open link, and who has used it. */
@Composable
private fun ColumnScope.OpenLink(
    link: AppLinkDto,
    downloads: Int,
    sharing: Sharing,
) {
    val left = rememberSecondsLeft(link, sharing::secondsLeft)
    LaunchedEffect(left) {
        if (left == 0) sharing.linkIsOver()
    }
    CodePicture(
        pngBase64 = link.qrPngBase64,
        description = stringResource(R.string.app_code),
        modifier = Modifier.align(Alignment.CenterHorizontally).keepScreenOn(),
    )
    Hint(stringResource(R.string.step_app_why))
    if (downloads > 0) GoodNews(stringResource(R.string.app_downloads, downloads))
    Foot {
        Sentence(stringResource(R.string.app_closes_in, clockTime(left)), GalaxyColors.gold)
        SmallButton(stringResource(R.string.app_stop), onClick = sharing::stopSharing)
    }
}

@Composable
private fun appFacts(app: SharedAppDto): String {
    val megabytes = ((app.size ?: 0) / MEGABYTE).roundToInt().coerceAtLeast(1)
    return stringResource(R.string.app_facts, app.version.orEmpty(), megabytes)
}

@Composable
private fun LinkStep(
    number: Int,
    state: TabletsUiState,
    secondsLeft: () -> Int,
    onShow: () -> Unit,
    modifier: Modifier,
) {
    val minted = state.minted
    val left = if (minted == null) 0 else rememberSecondsLeft(minted, secondsLeft)
    StepCard(number, stringResource(R.string.step_link), isOn = left > 0, modifier) {
        if (minted != null && left > 0) {
            CodePicture(
                pngBase64 = minted.qrPngBase64,
                description = stringResource(R.string.qr_code),
                modifier = Modifier.align(Alignment.CenterHorizontally).keepScreenOn(),
            )
            Hint(stringResource(R.string.step_link_why))
            GoodNews(stringResource(R.string.qr_waiting))
            Sentence(stringResource(R.string.qr_expires_in, clockTime(left)), GalaxyColors.gold)
        } else {
            EmptyCode(stringResource(R.string.show_code), state.minting, onClick = onShow)
            Hint(stringResource(R.string.step_link_why))
            if (minted != null) Sentence(stringResource(R.string.qr_expired_short), GalaxyColors.rose)
            state.mintError?.let { Sentence(mintErrorText(it), GalaxyColors.rose) }
        }
    }
}

/** The place of a code that is not there yet, with the button that shows it. */
@Composable
private fun ColumnScope.EmptyCode(
    words: String,
    isBusy: Boolean,
    onClick: () -> Unit,
) {
    Box(
        contentAlignment = Alignment.Center,
        modifier =
            Modifier
                .align(Alignment.CenterHorizontally)
                .widthIn(max = CodeSize)
                .fillMaxWidth()
                .heightIn(min = 170.dp)
                .drawBehind {
                    drawRoundRect(
                        color = GalaxyColors.line,
                        cornerRadius = CornerRadius(26.dp.toPx()),
                        style =
                            Stroke(
                                width = 2.dp.toPx(),
                                pathEffect = PathEffect.dashPathEffect(floatArrayOf(8.dp.toPx(), 6.dp.toPx())),
                            ),
                    )
                }.padding(12.dp),
    ) {
        MainButton(words, isBusy, onClick)
    }
}

@Composable
private fun MainButton(
    words: String,
    isBusy: Boolean,
    onClick: () -> Unit,
) {
    GoldButton(
        onClick = onClick,
        enabled = !isBusy,
        minHeight = 54.dp,
        textStyle = MaterialTheme.typography.titleMedium,
    ) {
        Text(text = words, textAlign = TextAlign.Center)
    }
}

@Composable
private fun SmallButton(
    words: String,
    onClick: () -> Unit,
) {
    QuietButton(onClick = onClick, textStyle = MaterialTheme.typography.titleSmall) { Text(words) }
}

/** What is said and what can be pressed under a code. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Foot(content: @Composable () -> Unit) {
    FlowRow(
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalArrangement = Arrangement.spacedBy(8.dp),
        itemVerticalAlignment = Alignment.CenterVertically,
        modifier = Modifier.fillMaxWidth(),
    ) {
        content()
    }
}

@Composable
private fun Sentence(
    words: String,
    color: Color,
    modifier: Modifier = Modifier,
) {
    Text(text = words, style = MaterialTheme.typography.titleSmall, color = color, modifier = modifier)
}

/** Something has just happened. A screen reader says it by itself. */
@Composable
private fun GoodNews(sentence: String) {
    Sentence(sentence, GalaxyColors.good, Modifier.semantics { liveRegion = LiveRegionMode.Polite })
}

/** Why the last press in this step did not work, in the words of the room when it said some. */
@Composable
private fun Trouble(
    trouble: StepTrouble?,
    step: AddStep,
) {
    if (trouble == null || trouble.step != step) return
    Sentence(trouble.sentence ?: stringResource(R.string.no_answer), GalaxyColors.rose)
}
