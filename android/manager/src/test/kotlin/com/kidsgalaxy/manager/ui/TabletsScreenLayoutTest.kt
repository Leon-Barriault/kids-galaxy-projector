package com.kidsgalaxy.manager.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.height
import androidx.compose.ui.unit.width
import com.kidsgalaxy.manager.QrMintError
import com.kidsgalaxy.manager.data.MintedTokenDto
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class TabletsScreenLayoutTest {
    @get:Rule
    val composeRule = createComposeRule()

    @Test
    fun errorPanelAndRetryHaveNonZeroBoundsInsideParentColumn() {
        composeRule.setContent {
            Column(Modifier.fillMaxSize()) {
                TabletsScreenBody(
                    tablets = emptyList(),
                    minted = null,
                    mintError = QrMintError.Network,
                    minting = false,
                    remainingSeconds = 0,
                    choosing = false,
                    pendingRemove = null,
                    onAdd = {},
                    onChooseKid = {},
                    onChooseManager = {},
                    onDismissChoose = {},
                    onRemove = {},
                    onConfirmRemove = {},
                    onDismissRemove = {},
                    onRelink = { _, _ -> },
                    onRetry = {},
                    onDismissError = {},
                    onNewCode = {},
                    onCancelQr = {},
                )
            }
        }

        composeRule.onNodeWithTag("qr-error-panel").assertIsDisplayed()
        composeRule.onNodeWithText("Try again").assertIsDisplayed()
        val panel = composeRule.onNodeWithTag("qr-error-panel").getUnclippedBoundsInRoot()
        val retry = composeRule.onNodeWithText("Try again").getUnclippedBoundsInRoot()
        assertTrue(panel.width > 0.dp && panel.height > 0.dp)
        assertTrue(retry.width > 0.dp && retry.height > 0.dp)
    }

    @Test
    fun qrOverlayHasNonZeroBoundsInsideParentColumn() {
        composeRule.setContent {
            Column(Modifier.fillMaxSize()) {
                TabletsScreenBody(
                    tablets = emptyList(),
                    minted =
                        MintedTokenDto(
                            token = "token",
                            role = "kid",
                            ttlSeconds = 300,
                            qrPngBase64 =
                                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
                            qrPayload = "KG1",
                        ),
                    mintError = null,
                    minting = false,
                    remainingSeconds = 120,
                    choosing = false,
                    pendingRemove = null,
                    onAdd = {},
                    onChooseKid = {},
                    onChooseManager = {},
                    onDismissChoose = {},
                    onRemove = {},
                    onConfirmRemove = {},
                    onDismissRemove = {},
                    onRelink = { _, _ -> },
                    onRetry = {},
                    onDismissError = {},
                    onNewCode = {},
                    onCancelQr = {},
                )
            }
        }

        composeRule.onNodeWithTag("qr-overlay").assertIsDisplayed()
        composeRule.onNodeWithText("Add a kid tablet").assertIsDisplayed()
        val overlay = composeRule.onNodeWithTag("qr-overlay").getUnclippedBoundsInRoot()
        assertTrue(overlay.width > 0.dp && overlay.height > 0.dp)
    }
}
