package com.kidsgalaxy.connection

/** Chooses the inactive Keystore alias so a replace never deletes the live key first. */
object EnrollmentAliases {
    fun stagingAlias(activeAlias: String): String =
        if (activeAlias == TabletKeyStore.STAGING_ALIAS) {
            TabletKeyStore.ALIAS
        } else {
            TabletKeyStore.STAGING_ALIAS
        }
}
