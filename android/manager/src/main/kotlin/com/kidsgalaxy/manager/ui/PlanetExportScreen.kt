package com.kidsgalaxy.manager.ui

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import android.content.res.Resources
import android.os.CancellationSignal
import android.os.ParcelFileDescriptor
import android.print.PageRange
import android.print.PrintAttributes
import android.print.PrintDocumentAdapter
import android.print.PrintDocumentInfo
import android.print.PrintManager
import android.util.Log
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.size
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.manager.ExportError
import com.kidsgalaxy.manager.ExportNotice
import com.kidsgalaxy.manager.ManagerUiState
import com.kidsgalaxy.manager.ManagerViewModel
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.data.ExportDocumentWriter
import com.kidsgalaxy.manager.data.PlanetDto
import kotlinx.coroutines.launch
import java.io.FileOutputStream
import java.io.IOException

private const val EXPORT_LOG_TAG = "KidsGalaxyExport"
private const val ANDROID_PRINT_FEATURE = "android.software.print"

internal enum class PrintFailureStage {
    UNAVAILABLE,
    LAUNCH,
}

internal class PrintStageException(
    val stage: PrintFailureStage,
    message: String,
    cause: Throwable? = null,
) : IllegalStateException(message, cause)

private class ServerPdfPrintAdapter(
    private val jobName: String,
    private val pdfBytes: ByteArray,
    private val writeFailedMessage: String,
) : PrintDocumentAdapter() {
    override fun onLayout(
        oldAttributes: PrintAttributes?,
        newAttributes: PrintAttributes?,
        cancellationSignal: CancellationSignal,
        callback: LayoutResultCallback,
        extras: android.os.Bundle?,
    ) {
        if (cancellationSignal.isCanceled) {
            callback.onLayoutCancelled()
            return
        }
        callback.onLayoutFinished(
            PrintDocumentInfo
                .Builder("$jobName.pdf")
                .setContentType(PrintDocumentInfo.CONTENT_TYPE_DOCUMENT)
                .setPageCount(1)
                .build(),
            true,
        )
    }

    override fun onWrite(
        pages: Array<out PageRange>,
        destination: ParcelFileDescriptor,
        cancellationSignal: CancellationSignal,
        callback: WriteResultCallback,
    ) {
        if (cancellationSignal.isCanceled) {
            callback.onWriteCancelled()
            return
        }
        try {
            FileOutputStream(destination.fileDescriptor).use { output ->
                output.write(pdfBytes)
                output.flush()
            }
            callback.onWriteFinished(arrayOf(PageRange.ALL_PAGES))
        } catch (error: IOException) {
            Log.e(EXPORT_LOG_TAG, "Could not stream server PDF to Android printing", error)
            callback.onWriteFailed(error.message ?: writeFailedMessage)
        }
    }
}

@Composable
fun PlanetExportActions(
    planet: PlanetDto,
    isStlPreparing: Boolean,
    stlEnabled: Boolean,
    onPrint: () -> Unit,
    onDownloadStl: () -> Unit,
) {
    val stlPreparingDescription = stringResource(R.string.stl_preparing_accessibility)

    Row(verticalAlignment = Alignment.CenterVertically) {
        IconButton(onClick = onPrint) {
            Icon(
                painter = painterResource(R.drawable.ic_print),
                contentDescription = stringResource(R.string.print_planet),
            )
        }
        IconButton(
            enabled = stlEnabled,
            onClick = onDownloadStl,
        ) {
            if (isStlPreparing) {
                CircularProgressIndicator(
                    modifier =
                        Modifier
                            .size(24.dp)
                            .semantics { contentDescription = stlPreparingDescription },
                    strokeWidth = 2.dp,
                )
            } else {
                Icon(
                    painter = painterResource(R.drawable.ic_download),
                    contentDescription = stringResource(R.string.download_stl),
                )
            }
        }
    }
}

internal fun startAndroidPrint(
    context: Context,
    jobName: String,
    pdfBytes: ByteArray,
    writeFailedMessage: String,
) {
    val activity =
        context.findActivity()
            ?: throw PrintStageException(
                PrintFailureStage.UNAVAILABLE,
                "No active Activity is available for Android printing",
            )

    if (!activity.packageManager.hasSystemFeature(ANDROID_PRINT_FEATURE)) {
        throw PrintStageException(
            PrintFailureStage.UNAVAILABLE,
            "This Android build does not provide the print framework",
        )
    }
    val printManager =
        activity.getSystemService(Context.PRINT_SERVICE) as? PrintManager
            ?: throw PrintStageException(
                PrintFailureStage.UNAVAILABLE,
                "Android print service is unavailable",
            )

    try {
        val attributes =
            PrintAttributes
                .Builder()
                .setMediaSize(PrintAttributes.MediaSize.NA_LETTER.asLandscape())
                .setColorMode(PrintAttributes.COLOR_MODE_COLOR)
                .build()
        printManager.print(
            jobName,
            ServerPdfPrintAdapter(jobName, pdfBytes, writeFailedMessage),
            attributes,
        )
    } catch (error: RuntimeException) {
        throw PrintStageException(
            PrintFailureStage.LAUNCH,
            error.message ?: error.javaClass.simpleName,
            error,
        )
    }
}

internal fun Context.findActivity(): Activity? {
    var current: Context? = this
    while (current is ContextWrapper) {
        if (current is Activity) return current
        val base = current.baseContext
        if (base === current) break
        current = base
    }
    return current as? Activity
}

internal fun PrintStageException.diagnosticDetail(): String {
    val source = cause ?: this
    val message = source.message?.trim().orEmpty()
    return if (message.isBlank()) {
        source.javaClass.simpleName
    } else {
        "${source.javaClass.simpleName}: ${message.take(180)}"
    }
}

internal fun printPdfFilename(
    planetId: String,
    planetName: String,
): String = "${safePlanetName(planetName)}_${planetId}_print.pdf"

internal fun stlFilename(
    planetId: String,
    planetName: String,
): String = "${safePlanetName(planetName)}_$planetId.stl"

internal fun safePlanetName(planetName: String): String =
    planetName
        .trim()
        .replace(Regex("[^A-Za-z0-9._-]+"), "_")
        .trim('_')
        .ifBlank { "planet" }

@Composable
fun ManagerExportEffects(
    state: ManagerUiState,
    viewModel: ManagerViewModel,
) {
    val context = LocalContext.current
    val resources = LocalResources.current
    val scope = rememberCoroutineScope()

    val printFallbackLauncher =
        rememberLauncherForActivityResult(
            ActivityResultContracts.CreateDocument("application/pdf"),
        ) { uri ->
            val bytes = viewModel.pendingPrintPdf()
            val detail = viewModel.printFallbackDetail()
            if (uri != null && bytes != null) {
                scope.launch {
                    try {
                        ExportDocumentWriter.write(context.contentResolver, uri, bytes)
                        viewModel.finishPrintFallback(saved = true, cancelledDetail = null)
                    } catch (error: Exception) {
                        viewModel.reportExportWriteFailure(error)
                    }
                }
            } else {
                viewModel.finishPrintFallback(saved = false, cancelledDetail = detail)
            }
        }

    val stlLauncher =
        rememberLauncherForActivityResult(
            ActivityResultContracts.CreateDocument("model/stl"),
        ) { uri ->
            val bytes = viewModel.pendingStl()
            if (uri != null && bytes != null) {
                scope.launch {
                    try {
                        ExportDocumentWriter.write(context.contentResolver, uri, bytes)
                        viewModel.finishStlSave()
                    } catch (error: Exception) {
                        viewModel.reportExportWriteFailure(error)
                    }
                }
            } else {
                viewModel.finishStlSave()
            }
        }

    LaunchedEffect(state.printJob) {
        val job = state.printJob ?: return@LaunchedEffect
        val pdfBytes = viewModel.pendingPrintPdf() ?: return@LaunchedEffect
        try {
            startAndroidPrint(
                context = context,
                jobName = resources.getString(R.string.print_job_name, job.planetName),
                pdfBytes = pdfBytes,
                writeFailedMessage = resources.getString(R.string.print_write_failed),
            )
            viewModel.markPrintLaunched()
        } catch (error: PrintStageException) {
            if (error.stage != PrintFailureStage.LAUNCH) {
                viewModel.reportPrintUnavailable()
                return@LaunchedEffect
            }
            val detail = error.diagnosticDetail()
            Log.e(EXPORT_LOG_TAG, "Android print dialog failed", error)
            viewModel.requestPrintFallback(detail)
        } catch (error: Exception) {
            viewModel.reportExportWriteFailure(error)
        }
    }

    LaunchedEffect(state.printFallback) {
        val fallback = state.printFallback ?: return@LaunchedEffect
        viewModel.acknowledgePrintFallbackLaunch()
        try {
            printFallbackLauncher.launch(printPdfFilename(fallback.planetId, fallback.planetName))
        } catch (error: RuntimeException) {
            Log.e(EXPORT_LOG_TAG, "Print fallback picker failed", error)
            viewModel.failPrintFallbackLaunch(fallback.detail)
        }
    }

    LaunchedEffect(state.stlSave) {
        val save = state.stlSave ?: return@LaunchedEffect
        viewModel.acknowledgeStlSaveLaunch()
        stlLauncher.launch(stlFilename(save.planetId, save.planetName))
    }

    LaunchedEffect(state.exportNotice) {
        val notice = state.exportNotice ?: return@LaunchedEffect
        val message =
            when (notice) {
                ExportNotice.StlPreparing -> resources.getString(R.string.stl_preparing)
                is ExportNotice.PrintFallbackSaving ->
                    resources.getString(R.string.print_start_failed_saving, notice.detail)
                is ExportNotice.PrintStartFailed ->
                    resources.getString(R.string.print_start_failed, notice.detail)
                ExportNotice.PrintFallbackSaved -> resources.getString(R.string.print_fallback_saved)
            }
        Toast.makeText(context, message, Toast.LENGTH_LONG).show()
        if (notice != ExportNotice.StlPreparing && notice !is ExportNotice.PrintFallbackSaving) {
            viewModel.clearExportNotice()
        }
    }

    LaunchedEffect(state.exportError) {
        val error = state.exportError ?: return@LaunchedEffect
        Log.e(EXPORT_LOG_TAG, "Planet export failed")
        Toast.makeText(context, exportErrorText(resources, error), Toast.LENGTH_LONG).show()
        viewModel.clearExportError()
    }
}

private fun exportErrorText(
    resources: Resources,
    error: ExportError,
): String =
    when (error) {
        is ExportError.Server ->
            resources.getString(R.string.export_server_failed, error.statusCode)
        is ExportError.InvalidPayload ->
            resources.getString(R.string.export_payload_invalid, error.exportName)
        ExportError.Network ->
            resources.getString(R.string.export_network_failed)
        ExportError.PrintUnavailable ->
            resources.getString(R.string.print_unavailable)
        is ExportError.Diagnostic ->
            resources.getString(R.string.export_failed_diagnostic, error.typeName)
    }
