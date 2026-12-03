# import time
# import subprocess
#
# def _reaper_shift_key(writer, key):
#     writer.send("{shift down}")
#     time.sleep(0.01)
#     writer.send(key)
#     time.sleep(0.01)
#     writer.send("{shift up}")
#     time.sleep(0.01)
#
# def _reaper_base(writer, writerMouse, type):
#     writer.send("{shift down}")
#     time.sleep(0.02)
#
#     # pos = os.popen('xdotool getmouselocation').read().split(" ")
#     # [X, Y] = [r.split(":")[1] for r in pos]
#     # os.popen('xdotool mousemove {} 480'.format(X))
#     subprocess.run(['zsh', '-c', 'eval $(xdotool getmouselocation --shell); xdotool mousemove $X 620'])
#
#     time.sleep(0.02)
#     writerMouse.send("{BTN_LEFT}")
#     time.sleep(0.04)
#     writerMouse.send("{BTN_LEFT}")
#     time.sleep(0.04)
#     writer.send("{shift up}")
#     time.sleep(0.10)
#     writer.send("{tab}")
#     time.sleep(0.02)
#     _reaper_shift_key(writer, "{tab}")
#     writer.send(type)
#     time.sleep(0.01)
#     writer.send(";")
#     writer.send("{ctrl down}")
#     time.sleep(0.02)
#     writer.send("v")
#     time.sleep(0.04)
#     writer.send("{ctrl up}")
#     time.sleep(0.01)
#
# def reaper_jap_regular(writer, writerMouse):
#     def fn():
#         _reaper_base(writer, writerMouse, "word")
#         writer.send(";")
#         writer.send("regular")
#         writer.send("{enter}")
#     return fn
#
# def reaper_jap_slow(writer, writerMouse):
#     def fn():
#         _reaper_base(writer, writerMouse, "word")
#         writer.send(";")
#         writer.send("slow")
#         writer.send("{enter}")
#     return fn
#
# def reaper_word_english(writer, writerMouse, idx):
#     def fn():
#         _reaper_base(writer, writerMouse, "word")
#         writer.send(";regular;{}".format(idx))
#         writer.send("{enter}")
#     return fn
#
# def reaper_jap_sentence(writer, writerMouse):
#     def fn():
#         _reaper_base(writer, writerMouse, "sentence")
#         writer.send(";")
#         writer.send("japanese")
#         writer.send("{enter}")
#     return fn
#
# def reaper_jap_sentence_slow(writer, writerMouse):
#     def fn():
#         _reaper_base(writer, writerMouse, "sentence")
#         writer.send(";")
#         writer.send("japanese-slow")
#         writer.send("{enter}")
#     return fn
#
# def reaper_eng_sentence(writer, writerMouse):
#     def fn():
#         _reaper_base(writer, writerMouse, "sentence")
#         writer.send(";")
#         writer.send("english")
#         writer.send("{enter}")
#     return fn
#
# def reaper_recording(writer, writerMouse):
#     def fn():
#         _reaper_base(writer, writerMouse, "recording")
#         writer.send("{enter}")
#     return fn
