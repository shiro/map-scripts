#!/usr/bin/env python3

# from pydualsense.pydualsense import pydualsense
#
# def debug(name):
#     def fn(state):
#         if not state: return
#         print(name)
#     return fn
#
# ds = pydualsense() # open controller
# ds.init() # initialize controller
#
# ds.r4_changed += debug("r4")
# ds.l4_changed += debug("l4")
# ds.r5_changed += debug("r5")
# ds.l5_changed += debug("l5")
# ds.dpad_down += debug("down")
# ds.cross_pressed += debug("cross")
# ds.light.setColorI(255,0,0) # set touchpad color to red
# ds.triggerL.setMode(TriggerModes.Rigid)
# ds.triggerL.setForce(1, 255)
# ds.close() # closing the controller
