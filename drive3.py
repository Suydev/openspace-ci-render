import asyncio
import openspace as OpenSpace
LY=9.4607e15
log=open("out/drive-log.txt","w",buffering=1)
def say(*a): print(*a,flush=True); print(*a,file=log)
async def main():
    api=OpenSpace.Api("127.0.0.1",4681); done=asyncio.Event()
    async def lua(s,wait=5):
        say("LUA",s[:140])
        try: await api.executeLuaScript(s,False)
        except Exception as e: say("LUA FAIL",repr(e))
        await asyncio.sleep(wait)
    async def shot(name):
        await lua("openspace.setPropertyValueSingle('RenderEngine.TakeScreenshot', nil)",30); say("SHOT",name)
    async def on_connect():
        say("connected")
        try:
            await lua("openspace.time.setTime('2027-06-21T12:00:00.000'); openspace.time.setPause(true)",5)
            for p in ["RenderEngine.ShowLog","RenderEngine.ShowVersion","RenderEngine.ShowCamera","Dashboard.IsEnabled"]:
                await lua(f"openspace.setPropertyValueSingle('{p}', false)",2)
            for n in ["EarthTrail","MoonTrail","EarthLabel","MoonLabel","EarthMarker","SunTrail","SunLabel","JupiterTrail","JupiterLabel","SaturnTrail","SaturnLabel","MarsTrail","VenusTrail"]:
                await lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)",1)
            await lua("openspace.globebrowsing.goToGeo('Earth', 20.0, 0.0, 17000000.0)",10)
            say("waiting tiles 180s"); await asyncio.sleep(180)
            await shot("01-earth-day")
            await lua("openspace.navigation.flyToHeight('Sun', 3.0e11, 20.0)",70); await shot("02-solar-2AU")
            await lua("openspace.navigation.flyToHeight('Sun', 1.5e13, 20.0)",70); await shot("03-neptune-100AU")
            await lua(f"openspace.navigation.jumpToNavigationState({{Anchor='Sun', Position={{{30000*LY},{30000*LY},{40000*LY}}}, Up={{0,1,0}}}})",40); await shot("04-milkyway-diag")
            await lua(f"openspace.navigation.jumpToNavigationState({{Anchor='Sun', Position={{0,0,{60000*LY}}}, Up={{0,1,0}}}})",40); await shot("05-milkyway-z")
            say("SEQUENCE DONE")
        except Exception as e: say("SEQUENCE ERROR",repr(e))
        finally: done.set()
    api.onConnect(on_connect)
    task=asyncio.create_task(api.connect())
    await asyncio.wait_for(done.wait(),1500); task.cancel()
asyncio.run(main())
