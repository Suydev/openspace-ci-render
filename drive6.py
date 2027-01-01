import asyncio
import openspace as OpenSpace
LY=9.4607e15
log=open("out/drive-log.txt","w",buffering=1)
def say(*a): print(*a,flush=True); print(*a,file=log)
async def main():
    api=OpenSpace.Api("127.0.0.1",4681); done=asyncio.Event()
    async def lua(s,wait=5):
        say("LUA",s[:160])
        try: await api.executeLuaScript(s,False)
        except Exception as e: say("LUA FAIL",repr(e))
        await asyncio.sleep(wait)
    async def on_connect():
        say("connected")
        try:
            await lua("openspace.time.setTime('2027-06-21T12:00:00.000'); openspace.time.setPause(true)",5)
            for p in ["RenderEngine.ShowLog","RenderEngine.ShowVersion","RenderEngine.ShowCamera","Dashboard.IsEnabled"]:
                await lua(f"openspace.setPropertyValueSingle('{p}', false)",2)
            for n in ["EarthTrail","MoonTrail","EarthLabel","MoonLabel","EarthMarker","SunTrail","SunLabel","JupiterTrail","JupiterLabel","SaturnTrail","SaturnLabel","MarsTrail","MarsLabel","VenusTrail","VenusLabel"]:
                await lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)",1)
            # session recording: screenshots only save during playback
            await lua("openspace.sessionRecording.startRecording('ci17')",5)
            await lua("openspace.globebrowsing.goToGeo('Earth', 20.0, 0.0, 17000000.0)",10)
            say("earth settle 150s"); await asyncio.sleep(150); say("PICK 01-earth")
            # jumps, not fly: flyToHeight lagged on llvmpipe, never arrived
            await lua("openspace.navigation.jumpToNavigationState({Anchor='Sun', Position={0,0,7.5e10}, Up={0,1,0}})",10)
            say("solar 2AU settle 150s"); await asyncio.sleep(150); say("PICK 02-solar-2AU")
            await lua("openspace.navigation.jumpToNavigationState({Anchor='Sun', Position={0,0,1.5e13}, Up={0,1,0}})",10)
            say("neptune 100AU settle 150s"); await asyncio.sleep(150); say("PICK 03-neptune-100AU")
            await lua(f"openspace.navigation.jumpToNavigationState({{Anchor='Sun', Position={{{90000*LY},{90000*LY},{120000*LY}}}, Up={{0,1,0}}}})",10)
            say("milkyway diag settle 210s"); await asyncio.sleep(210); say("PICK 04-milkyway-diag")
            await lua(f"openspace.navigation.jumpToNavigationState({{Anchor='Sun', Position={{0,0,{150000*LY}}}, Up={{0,1,0}}}})",10)
            say("milkyway z settle 150s"); await asyncio.sleep(150); say("PICK 05-milkyway-z")
            await lua("openspace.sessionRecording.stopRecording()",10)
            await lua("openspace.sessionRecording.enableTakeScreenShotDuringPlayback(1)",5)
            await lua("openspace.sessionRecording.startPlayback('ci17')",10)
            say("playback screenshots 360s"); await asyncio.sleep(360)
            await lua("openspace.sessionRecording.disableTakeScreenShotDuringPlayback()",5)
            await lua("openspace.sessionRecording.stopPlayback()",10)
            say("SEQUENCE DONE")
        except Exception as e: say("SEQUENCE ERROR",repr(e))
        finally: done.set()
    api.onConnect(on_connect)
    task=asyncio.create_task(api.connect())
    await asyncio.wait_for(done.wait(),2100); task.cancel()
asyncio.run(main())
