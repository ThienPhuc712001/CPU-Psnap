import sys
import os

try:
    from pyadl import ADLManager
    print("pyadl imported successfully.")
    
    adl_manager = ADLManager.getInstance()
    if adl_manager:
        print("ADLManager instance created.")
        devices = adl_manager.getDevices()
        if devices:
            print(f"Found {len(devices)} AMD devices.")
            for i, device in enumerate(devices):
                print(f"\n--- Device {i} ---")
                print(f"Device object type: {type(device)}")
                print(f"Device attributes: {dir(device)}")
                # Try to get name directly or from a common attribute
                try:
                    print(f"Name (attempt 1): {device.name}")
                except AttributeError:
                    pass
                try:
                    print(f"Name (attempt 2): {device.AdapterName}")
                except AttributeError:
                    pass
                try:
                    print(f"Name (attempt 3): {device.adapter_name}")
                except AttributeError:
                    pass
                
                # Attempt to get other details, handling potential errors
                try:
                    print(f"Temperature: {device.getCurrentTemperature()} C")
                except Exception as e: print(f"Temperature error: {e}")
                try:
                    print(f"Usage: {device.getCurrentUsage()} %")
                except Exception as e: print(f"Usage error: {e}")
                try:
                    print(f"Core Clock: {device.getCurrentEngineClock()} MHz")
                except Exception as e: print(f"Core Clock error: {e}")
                try:
                    print(f"Memory Clock: {device.getCurrentMemoryClock()} MHz")
                except Exception as e: print(f"Memory Clock error: {e}")
                try:
                    print(f"Fan Speed: {device.getCurrentFanSpeed()} %")
                except Exception as e: print(f"Fan Speed error: {e}")
                try:
                    print(f"Power: {device.getCurrentPower()} W")
                except Exception as e: print(f"Power error: {e}")
        else:
            print("No AMD devices found by pyadl.")
    else:
        print("Failed to get ADLManager instance.")

except ImportError:
    print("pyadl not found or failed to import.")
except Exception as e:
    print(f"An error occurred: {e}")
