# GLB 첫 메시에 빈 모양 키(모두 0)를 넣음: MouthOpen MouthWide MouthRound Blink (glb_입모양고치기.py 가 이 이름 키를 채움)
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); from glbio import *
src, dst = sys.argv[1], sys.argv[2]; names = sys.argv[3].split(",") if len(sys.argv) > 3 else ["MouthOpen", "MouthWide", "MouthRound", "Blink"]
j, v = load(src); m = j["meshes"][0]; pr = m["primitives"][0]
n = j["accessors"][pr["attributes"]["POSITION"]]["count"]
pr["targets"] = [{"POSITION": add(j, v, np.zeros((n, 3), np.float32), 5126, "VEC3", 34962, True)} for _ in names]
m["extras"] = {"targetNames": names}; m["weights"] = [0.0] * len(names)
save(j, v, dst); print("ok", names)
