import traceback
P = r"C:\dev\chizhouxueyuan25jike2ban2\models\scripts\refine_estop_hmi.py"
src = open(P, "r", encoding="utf-8").read()
print("chars:", len(src), "| bom:", src.startswith("\ufeff"))
try:
    compile(src, P, "exec")
    print("COMPILE_OK")
except SyntaxError:
    print("SYNTAX_ERROR")
    print(traceback.format_exc())
