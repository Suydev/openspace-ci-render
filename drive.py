import asyncio, sys
import openspace as OpenSpace
LY = 9.4607e15
log = open("out/drive-log.txt", "w", buffering=1)
def say(*a): print(*a, flush=True); print(*a, file=log)

async def main():
    api = OpenSpace.Api("127.0.0.1", 4681)
    done = asyncio.Event()
    async def lua(script, wait=5):
        say("LUA", script[:120])
        try: await api.executeLuaScript(script, False)
        except Exception as e: say("LUA FAIL", repr(e))
        await asyncio.sleep(wait)
    async def shot(name):
        await lua("openspace.setPropertyValueSingle('RenderEngine.TakeScreenshot', nil)", 5)
        await lua("if openspace.takeScreenshot then openspace.takeScreenshot() end", 10)
        say("SHOT", name)
    async def on_connect():
        say("connected")
        try:
            await lua("openspace.time.setPause(true)", 5)
            await lua("openspace.setPropertyValueSingle('RenderEngine.ShowLog', false)", 2)
            await lua("openspace.setPropertyValueSingle('RenderEngine.ShowVersion', false)", 2)
            await lua("openspace.setPropertyValueSingle('RenderEngine.ShowCamera', false)", 20)
            await shot("00-start")
            await lua("openspace.navigation.flyTo('Earth', 15.0)", 45)
            await shot("01-earth")
            await lua("openspace.navigation.flyToHeight('Sun', 3.0e11, 20.0)", 60)
            await shot("02-solar-2AU")
            await lua("openspace.navigation.flyToHeight('Sun', 1.5e13, 20.0)", 60)
            await shot("03-neptune-orbit-100AU")
            for name, pos in [
                ("04-milkyway-z", (0,0,60000*LY)),
                ("05-milkyway-x", (60000*LY,0,0)),
                ("06-milkyway-y", (0,60000*LY,0)),
                ("07-milkyway-diag", (30000*LY,30000*LY,40000*LY)),
            ]:
                await lua(f"openspace.navigation.jumpToNavigationState({{Anchor='Sun', Position={{{pos[0]},{pos[1]},{pos[2]}}}, Up={{0,1,0}}}})", 30)
                await shot(name)
            say("SEQUENCE DONE")
        except Exception as e:
            say("SEQUENCE ERROR", repr(e))
        finally:
            done.set()
    api.onConnect(on_connect)
    task = asyncio.create_task(api.connect())
    await asyncio.wait_for(done.wait(), 1200)
    task.cancel()
asyncio.run(main())
