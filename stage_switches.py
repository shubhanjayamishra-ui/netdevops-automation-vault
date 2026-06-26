import os
from nornir import InitNornir
from nornir_netmiko.tasks import netmiko_send_config, netmiko_send_command
from nornir_utils.plugins.functions import print_result

def configure_juniper_base(task):
    # Extract host-specific data from hosts.yaml
    mgmt_ip = task.host['mgmt_ip']
    gateway = task.host['gateway']
    uplink = task.host['uplink_port']
    
    print(f"\n--- Starting Automation for {task.host.name} ---")
    
    # 1. PRE-CHECK: Verify OS Version
    print(f"🔍 Running Pre-Check: Checking Junos OS version...")
    version_output = task.run(
        task=netmiko_send_command, 
        command_string="show version"
    )
    # Print the first couple of lines of the version output to the screen
    print(f"ℹ️ Current Device Info:\n{version_output.result.splitlines()[0]}")

    # 2. CONFIGURATION DEPLOYMENT
    commands = [
        f"set interfaces me0 unit 0 family inet address {mgmt_ip}",
        f"set routing-options static route 0.0.0.0/0 next-hop {gateway}",
        f"set interfaces {uplink} description 'Uplink_to_Core_Router'",
        f"set interfaces {uplink} unit 0 family ethernet-switching interface-mode trunk",
        "set system services ssh root-login allow",
        "set system services netconf ssh",
        "set system login user pam-admin class super-user",
        "set system login user pam-admin authentication plain-text-password-value 'subham123'"
    ]
    
    print(f"🚀 Pushing base staging configuration...")
    task.run(task=netmiko_send_config, config_commands=commands)
    
    print(f"💾 Committing changes permanently...")
    task.run(task=netmiko_send_config, config_commands=["commit"])

    # 3. POST-CHECK: Verify Reachability via Port 23 Uplink
    print(f"⚡ Running Post-Check: Verifying gateway reachability...")
    ping_output = task.run(
        task=netmiko_send_command, 
        command_string=f"ping count 3 {gateway}"
    )
    print(f"📡 Ping Results:\n{ping_output.result}")

def main():
    nr = InitNornir(
        inventory={
            "plugin": "SimpleInventory",
            "options": {
                "host_file": "hosts.yaml",
                "group_file": "groups.yaml"
            }
        }
    )
    result = nr.run(task=configure_juniper_base)
    print_result(result)

if __name__ == "__main__":
    main()
