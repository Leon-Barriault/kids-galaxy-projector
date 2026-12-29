"""Share an app and the Wi-Fi with a new tablet.

The manager tablet and the manager page use these routes with the manager role. The
setup page has the same ones, for whoever holds the setup code of this computer.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.api.auth import ClientRole
from app.api.blocking import run_blocking
from app.api.container import ApiContainer
from app.api.enrollment_routes import require_setup_code
from app.api.http_errors import detail_for
from app.api.qr_code import qr_png_base64
from app.application.app_sharing import AppSharing
from app.domain.enrollment import TabletRole
from app.domain.enrollment_errors import SetupLockedError
from app.domain.errors import NotFoundError
from app.domain.room_wifi import RoomWifi
from app.ports import WifiStore


class WifiRequest(BaseModel):
    name: str = Field(max_length=64)
    password: str = Field(max_length=64)


def build_app_sharing_router(
    container: ApiContainer, sharing: AppSharing, wifi_store: WifiStore
) -> APIRouter:
    def with_setup_code(request: Request) -> None:
        require_setup_code(request, container)
        if container.enrollment is None or not container.enrollment.setup_is_unlocked():
            raise SetupLockedError()

    router = APIRouter()
    manager_only = container.authorizer.dependency(ClientRole.MANAGER)
    for prefix, guard in (("/api/admin", manager_only), ("/api/setup", with_setup_code)):
        router.include_router(
            _routes(sharing, wifi_store), prefix=prefix, dependencies=[Depends(guard)]
        )
    return router


def _routes(sharing: AppSharing, wifi_store: WifiStore) -> APIRouter:
    router = APIRouter()

    @router.get("/apps")
    async def shared_apps(request: Request):
        def describe(role: TabletRole) -> dict:
            app, trouble = sharing.app_for(role)
            link = sharing.link_of(role)
            return {
                "version": app.version_name if app else None,
                "size": app.size if app else None,
                "problem": trouble and detail_for(request, trouble),
                "link": link
                and {"seconds_left": sharing.seconds_left(link), "downloads": link.downloads},
            }

        def look() -> dict:
            wifi = wifi_store.load()
            return {
                "apps": {role.value: describe(role) for role in TabletRole},
                "wifi_name": wifi and wifi.name,
            }

        return _no_store(await run_blocking(look))

    @router.post("/apps/{role}/link")
    async def share_app(role: str):
        link = await run_blocking(sharing.open, role)
        return _no_store(
            {
                "url": link.url,
                "qr_payload": link.url,
                "qr_png_base64": qr_png_base64(link.url),
                "ttl_seconds": link.seconds_left,
                "version": link.app.version_name,
                "size": link.app.size,
            }
        )

    @router.delete("/apps/{role}/link")
    async def stop_sharing(role: str):
        await run_blocking(sharing.close, role)
        return _no_store({"closed": True})

    @router.get("/wifi")
    async def wifi_code():
        wifi = await run_blocking(wifi_store.load)
        if wifi is None:
            raise NotFoundError(message_key="wifi_unknown")
        return _wifi_payload(wifi)

    @router.put("/wifi")
    async def remember_wifi(body: WifiRequest):
        wifi = RoomWifi(name=body.name, password=body.password)
        await run_blocking(wifi_store.save, wifi)
        return _wifi_payload(wifi)

    @router.delete("/wifi")
    async def forget_wifi():
        await run_blocking(wifi_store.save, None)
        return _no_store({"forgotten": True})

    return router


def _wifi_payload(wifi: RoomWifi) -> JSONResponse:
    code = wifi.code()
    return _no_store({"name": wifi.name, "qr_payload": code, "qr_png_base64": qr_png_base64(code)})


def _no_store(payload: dict) -> JSONResponse:
    return JSONResponse(payload, headers={"Cache-Control": "no-store"})
