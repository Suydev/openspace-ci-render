import bpy, os, time
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'
sc.eevee.taa_render_samples=16
sc.render.resolution_x=540; sc.render.resolution_y=960
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=0.6
out=os.environ.get('TENNIS_OUT','.')
sc.render.filepath=os.path.join(out,'frames','')
sc.render.image_settings.file_format='PNG'
t=time.time(); bpy.ops.render.render(animation=True); print('RENDER_SEC',round(time.time()-t,1))
