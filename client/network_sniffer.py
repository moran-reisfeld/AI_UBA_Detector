
from scapy.all import sniff
from scapy.layers.inet import IP
from datetime import datetime


def start_sniffing(callback, local_ip):

    def handle_packet(packet):
        if IP not in packet:
            return

        # Only count outgoing packets.
        if packet[IP].src != local_ip:
            return

        data = {
            "event_type": "network",
            "timestamp": datetime.now().isoformat(),
            "data": {
                "destination_ip": packet[IP].dst,
                "packet_size": len(packet)
            }
        }

        callback(data)

    sniff(
        filter="ip",
        prn=handle_packet,
        store=False
    )
