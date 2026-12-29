package com.kidsgalaxy.kiosk

import android.Manifest
import android.app.Activity
import android.app.admin.DevicePolicyManager
import android.content.ComponentName
import android.content.pm.PackageManager
import com.kidsgalaxy.DeviceAdminReceiver
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

/** The lock keeps children out of everything else, and still lets an adult link the tablet again. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35])
class KioskEnforcerTest {
    private val activity = Robolectric.buildActivity(Activity::class.java).create().get()
    private val policy = activity.getSystemService(DevicePolicyManager::class.java)
    private val camera get() = activity.checkSelfPermission(Manifest.permission.CAMERA)

    @Test
    fun `a locked tablet can read a code, because nobody can allow the camera there`() {
        val admin = ComponentName(activity, DeviceAdminReceiver::class.java)
        shadowOf(policy).setDeviceOwner(admin)

        KioskEnforcer.apply(activity)

        assertEquals(DevicePolicyManager.PERMISSION_POLICY_AUTO_DENY, policy.getPermissionPolicy(admin))
        assertEquals(PackageManager.PERMISSION_GRANTED, camera)
    }

    @Test
    fun `a tablet that is not locked asks for the camera as usual`() {
        KioskEnforcer.apply(activity)

        assertEquals(PackageManager.PERMISSION_DENIED, camera)
    }
}
