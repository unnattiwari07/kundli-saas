import flatlib
import inspect
try:
    print("FLATLIB PATH:", inspect.getfile(flatlib))
except:
    print("Could not find path")

from flatlib import const
print("Has AYANAMSA_MODE?", hasattr(const, 'AYANAMSA_MODE'))
print("Has SIDEREAL?", hasattr(const, 'SIDEREAL'))
print("Has LAHIRI?", hasattr(const, 'LAHIRI'))
