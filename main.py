import asyncio
from network.server import handle_client
from config import SERVER_HOST, SERVER_PORT, get_network_addresses, save_server_ip, generate_pw3270_session, get_firm_name


async def main():
    net = get_network_addresses()
    host = SERVER_HOST
    port = SERVER_PORT

    # ── Portable: detect and save IP, regenerate client files ────────────────
    chosen_ip = save_server_ip(net)
    generate_pw3270_session(chosen_ip, port)

    server = await asyncio.start_server(handle_client, host, port)

    # ── Startup banner ───────────────────────────────────────────────────────
    print()
    print("=" * 65)
    firm = get_firm_name() or "LEGAL MANAGEMENT SYSTEM"
    print(f"  {firm.upper()} - MAINFRAME 3270 SERVER")
    print("  [ PORTABLE VERSION ]")
    print("=" * 65)
    print(f"  [*] Listening on : {host}:{port}")
    print(f"  [*] Local Access : 127.0.0.1:{port}")
    if net.get('lan'):
        print(f"  [*] Local Network: {net['lan']}:{port}")
    if net.get('tailscale'):
        print(f"  [*] Tailscale    : {net['tailscale']}:{port}")
    print("-" * 65)
    print(f"  >>> ADDRESS FOR OTHER COMPUTERS: {chosen_ip}:{port}")
    print("-" * 65)
    print("  To connect from another machine on the same network:")
    print(f"    1. Open pw3270")
    print(f"    2. Connect to:  {chosen_ip}:{port}")
    print("=" * 65)
    print("  Waiting for 3270 emulator connections...")
    print("=" * 65)
    print()

    async with server:
        await server.serve_forever()


if __name__ == '__main__':
    asyncio.run(main())