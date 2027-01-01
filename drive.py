import asyncio, sys, time
import openspace as OpenSpace

LY = 9.4607e15
log = open("out/drive-log.txt", "w", buffering=1)
def say(*a):
    print(*a, flush=True); print(*a, file=log)

async def call(coro, name, timeout=60):
    try:
        r = await asyncio.wait_for(coro, timeout)
        say(name, "OK", r)
        return r
    except Exception as e:
        say(name, "FAIL", repr(e))
        return None

async def shot(os_, name):
    await call(os_.setPropertyValueSingle("RenderEngine.TakeScreenshot", None), "shot:"+name, 30)
    await asyncio.sleep(8)

async def main():
    for port in (4681, 4682):
        api = OpenSpace.Api("localhost", port)
        done = asyncio.Event()
        async def on_connect():
            say("connected port", port)
            try:
                os_ = await api.library()
                say("library", os_)
                # clean frame attempts (non-fatal)
                for prop, val in [
                    ("RenderEngine.ShowLog", False),
                    ("RenderEngine.ShowVersion", False),
                    ("RenderEngine.ShowCamera", False),
                ]:
                    await call(os_.setPropertyValueSingle(prop, val), prop, 20)
                await call(os_.time.setPause(True), "pause", 20)
                await asyncio.sleep(20)
                await shot(os_, "00-start")
                # Earth true scale
                await call(os_.navigation.flyTo("Earth", 15.0), "flyTo Earth", 30)
                for i in range(3):
                    await asyncio.sleep(15); await shot(os_, f"01-earth-{i}")
                # Solar system: 2 AU then 100 AU above Sun
                await call(os_.navigation.flyToHeight("Sun", 3.0e11, 20.0), "fly Sun 2AU", 30)
                for i in range(3):
                    await asyncio.sleep(15); await shot(os_, f"02-solar-{i}")
                await call(os_.navigation.flyToHeight("Sun", 1.5e13, 20.0), "fly Sun 100AU", 30)
                await asyncio.sleep(30); await shot(os_, "03-neptune-orbit")
                # Milky Way: 60,000 ly from Sun, 3 axes (Earth invisible dot = true scale)
                for name, pos in [
                    ("04-milkyway-z", [0, 0, 60000*LY]),
                    ("05-milkyway-x", [60000*LY, 0, 0]),
                    ("06-milkyway-y", [0, 60000*LY, 0]),
                    ("07-milkyway-diag", [30000*LY, 30000*LY, 40000*LY]),
                ]:
                    state = {"Anchor": "Sun", "Position": pos, "Up": [0, 1, 0]}
                    await call(os_.navigation.jumpToNavigationState(state), "jump "+name, 30)
                    await asyncio.sleep(25); await shot(os_, name)
                say("SEQUENCE DONE")
            except Exception as e:
                say("SEQUENCE ERROR", repr(e))
            finally:
                done.set()
        api.onConnect(on_connect)
        try:
            task = asyncio.create_task(api.connect())
            await asyncio.wait_for(done.wait(), 900)
            task.cancel()
            return
        except Exception as e:
            say("port", port, "failed", repr(e))
    say("ALL PORTS FAILED"); sys.exit(2)

asyncio.run(main())
