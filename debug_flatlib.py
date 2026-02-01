import flatlib
print("FLATLIB DIR:", dir(flatlib))
try:
    from flatlib import const
    print("CONST DIR:", dir(const))
except:
    print("No const")
