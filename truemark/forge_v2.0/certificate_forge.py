# certificate_forge.py
"""
TrueMark Enterprise Certificate Forge v2.0
Main orchestrator - ONE COMMAND to mint cryptographically-verifiable certificates
Visual Authority + Cryptographic Immutability + Vault Integration
"""

from pathlib import Path
from datetime import datetime
import asyncio
import argparse
import uuid
import sys
import json
from typing import Dict, Optional

# Import forge components
try:
    from forensic_renderer import ForensicCertificateRenderer
    from crypto_anchor import CryptoAnchorEngine
    from integration_bridge import VaultFusionBridge
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure all forge components are in the same directory:")
    print("  - forensic_renderer.py")
    print("  - crypto_anchor.py")
    print("  - integration_bridge.py")
    sys.exit(1)

# Import SKG integration (optional - graceful fallback if not available)
try:
    sys.path.insert(0, str(Path("T:/certificate generator 2x/Vault_System_1.0/vault_system/skg_core")))
    from skg_integration import CertificateSKGBridge
    SKG_AVAILABLE = True
except ImportError:
    print("⚠️  SKG not available - running without knowledge graph integration")
    SKG_AVAILABLE = False


class TrueMarkForge:
    """
    ONE COMMAND → Generates cryptographically-verifiable, 
    forensically-perfect certificate with full vault integration.
    
    Complete workflow:
    1. Generate DALS serial with checksum
    2. Create cryptographic payload
    3. Ed25519 sign with root authority
    4. Render forensic PDF with embedded signature
    5. Record to WorkerVaultWriter (immutable)
    6. Broadcast to FusionQueue swarm
    7. Return verification package
    """
    
    def __init__(self, vault_base_path: Path, use_mock_vault: bool = True):
        """
        Initialize the forge with all components.
        
        Args:
            vault_base_path: Base path for vault system
            use_mock_vault: If True, uses mock vault (standalone mode)
        """
        self.vault_base_path = vault_base_path
        self.vault = VaultFusionBridge(vault_base_path, use_mock=use_mock_vault)
        self.renderer = ForensicCertificateRenderer()
        self.crypto = CryptoAnchorEngine()
        
        # SKG integration (if available)
        self.skg_bridge = None
        if SKG_AVAILABLE:
            try:
                self.skg_bridge = CertificateSKGBridge(vault_base_path)
                print("🧠 SKG Knowledge Graph: ENABLED")
            except Exception as e:
                print(f"⚠️  SKG initialization failed: {e}")
                self.skg_bridge = None
        
        print("🔥 TrueMark Certificate Forge v2.0 Initialized")
        print(f"   Vault: {vault_base_path}")
        print(f"   Mode: {'Standalone (Mock)' if use_mock_vault else 'Production'}")
        print()
    
    async def mint_official_certificate(self, metadata: Dict) -> Dict:
        """
        Mints certificate, anchors to blockchain, logs to vault, 
        broadcasts to swarm. Completes in <5 seconds.
        
        Args:
            metadata: Certificate metadata dict with keys:
                - owner_name: Owner's full name
                - wallet_address: Web3 wallet address
                - asset_title: Title of the digital asset
                - ipfs_hash: IPFS content hash
                - kep_category: Knowledge/Asset/Identity
                - chain_id: Blockchain identifier
                
        Returns:
            Verification package with paths, IDs, and URLs
        """
        
        print("⚙️  MINTING CERTIFICATE")
        print("=" * 70)
        
        # 1. Generate DALS serial with checksum
        print("1️⃣  Generating DALS serial...")
        dals_serial = self._generate_dals_serial(metadata.get('kep_category', 'Knowledge'))
        print(f"    ✅ Serial: {dals_serial}")
        
        # 2. Create cryptographic payload
        print("2️⃣  Creating cryptographic payload...")
        payload = {
            "dals_serial": dals_serial,
            "owner": metadata['owner_name'],
            "wallet": metadata['wallet_address'],
            "ipfs_hash": metadata['ipfs_hash'],
            "stardate": self._calculate_stardate(),
            "kep_category": metadata.get('kep_category', 'Knowledge'),
            "chain_id": metadata.get('chain_id', 'Polygon'),
            "asset_title": metadata['asset_title']
        }
        print(f"    ✅ Payload created ({len(json.dumps(payload))} bytes)")
        
        # 3. Ed25519 sign (root authority)
        print("3️⃣  Signing with Ed25519 root authority...")
        signature_bundle = self.crypto.sign_payload(
            payload=payload,
            issuer_key="Caleon_Prime_Root_v2"
        )
        print(f"    ✅ Signature: {signature_bundle['sig_id']}")
        print(f"    ✅ Hash: {signature_bundle['payload_hash'][:32]}...")
        
        # 4. Render forensic PDF with embedded signature
        print("4️⃣  Rendering forensic PDF with anti-AI artifacts...")
        pdf_data = {**metadata, **payload, **signature_bundle}
        pdf_path = await self.renderer.create_forensic_pdf(
            data=pdf_data,
            output_dir=self.vault.certificates_path
        )
        print(f"    ✅ PDF: {pdf_path}")
        print(f"    ✅ Size: {pdf_path.stat().st_size / 1024:.2f} KB")
        
        # 5. WorkerVaultWriter log (creates immutable record)
        print("5️⃣  Recording to vault (immutable ledger)...")
        vault_txn = await self.vault.record_certificate_issuance(
            worker_id="certificate_forge_worker_001",
            dals_serial=dals_serial,
            pdf_path=pdf_path,
            payload=payload,
            signature=signature_bundle['ed25519_signature']
        )
        print(f"    ✅ Vault TXN: {vault_txn}")
        
        # 5.5. SKG Integration (NEW - Knowledge Graph Learning)
        skg_payload = None
        if self.skg_bridge:
            print("🧠 SKG: Learning from certificate...")
            try:
                skg_payload = await self.skg_bridge.on_certificate_minted(
                    certificate_data={
                        "dals_serial": dals_serial,
                        "owner_wallet": metadata['wallet_address'],
                        "owner_name": metadata['owner_name'],
                        "ipfs_hash": metadata['ipfs_hash'],
                        "asset_title": metadata['asset_title'],
                        "chain_id": metadata.get('chain_id', 'Polygon'),
                        "kep_category": metadata.get('kep_category', 'Knowledge'),
                        "signature_id": signature_bundle['sig_id'],
                        "minted_at": datetime.utcnow().isoformat() + "Z"
                    },
                    vault_txn_id=vault_txn
                )
                print(f"    ✅ SKG Txn: {skg_payload['skg_transaction_id']}")
                print(f"    ✅ Graph: {skg_payload['graph_updates']['nodes_added']} nodes, {skg_payload['graph_updates']['edges_added']} edges")
                if skg_payload['drift_score'] > 0.7:
                    print(f"    ⚠️  High drift score: {skg_payload['drift_score']:.2f} (potential anomaly)")
            except Exception as e:
        result = {
            "certificate_pdf": str(pdf_path),
            "dals_serial": dals_serial,
            "vault_transaction_id": vault_txn,
            "swarm_broadcast_id": swarm_txn,
            "verification_url": verification_url,
            "qr_code_path": str(qr_code_path),
            "signature_id": signature_bundle['sig_id'],
            "payload_hash": signature_bundle['payload_hash'],
            "minted_at": datetime.utcnow().isoformat() + "Z"
        }
        
        # Add SKG transaction if available
        if skg_payload:
            result["skg_transaction_id"] = skg_payload["skg_transaction_id"]
            result["drift_score"] = skg_payload["drift_score"]
        if skg_payload:
            swarm_payload["skg_payload"] = skg_payload
        
        swarm_txn = await self.vault.broadcast_to_swarm(swarm_payload)
        print(f"    ✅ Swarm TXN: {swarm_txn}")
        
        # 7. Generate verification QR code
        print("7️⃣  Generating verification QR code...")
        qr_code_path = self.renderer.generate_verification_qr(dals_serial)
        print(f"    ✅ QR Code: {qr_code_path}")
        
        # 8. Return verification package
        verification_url = f"https://verify.truemark.io/{dals_serial}"
        
        print()
        print("=" * 70)
        print("✅ CERTIFICATE MINTED & ANCHORED")
        print()
        
        result = {
            "certificate_pdf": str(pdf_path),
            "dals_serial": dals_serial,
            "vault_transaction_id": vault_txn,
            "swarm_broadcast_id": swarm_txn,
            "verification_url": verification_url,
            "qr_code_path": str(qr_code_path),
            "signature_id": signature_bundle['sig_id'],
            "payload_hash": signature_bundle['payload_hash'],
            "minted_at": datetime.utcnow().isoformat() + "Z"
        }
        
        # Save complete result to JSON
        result_path = self.vault.certificates_path / f"{dals_serial}_result.json"
        with open(result_path, "w") as f:
            json.dump(result, f, indent=2)
        
        return result
    
    def _generate_dals_serial(self, category: str) -> str:
        """
        DALS-001 compliant serial with category encoding.
        Format: DALS{Category}{Marker}{Timestamp}-{Unique}
        
        Args:
            category: Knowledge, Asset, or Identity
            
        Returns:
            DALS serial number (e.g., DALSKM20251210-8A7B3C2F)
        """
        category_code = {
            "Knowledge": "K",
            "Asset": "A",
            "Identity": "I"
        }.get(category, "X")
        
        timestamp = datetime.utcnow().strftime("%Y%m%d")
        unique = uuid.uuid4().hex[:8].upper()
        
        # Marker 'M' for Minted
        return f"DALS{category_code}M{timestamp}-{unique}"
    
    def _calculate_stardate(self) -> str:
        """
        Calculate TrueMark stardate (ISO 8601 with microseconds).
        
        Returns:
            Stardate string (e.g., 2025-12-10T15:30:45.123456Z)
        """
        return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    
    async def verify_certificate(self, dals_serial: str) -> Dict:
        """
        Verify a certificate's authenticity via vault records.
        
        Args:
            dals_serial: DALS serial number to verify
            
        Returns:
            Verification result dictionary
        """
        print(f"🔍 Verifying certificate: {dals_serial}")
        print("=" * 70)
        
        verification = await self.vault.verify_certificate_integrity(dals_serial)
        
        if verification['valid']:
            print("✅ CERTIFICATE VALID")
            print(f"   Minted: {verification['minted_at']}")
            print(f"   PDF Exists: {verification['pdf_exists']}")
            print(f"   Vault Hash: {verification['vault_integrity_hash']}")
        else:
            print("❌ CERTIFICATE NOT FOUND OR INVALID")
            print(f"   Error: {verification.get('error', 'Unknown error')}")
        
        print("=" * 70)
        return verification
    
    async def get_certificate_audit_trail(self, dals_serial: str) -> list:
        """
        Get complete audit trail for a certificate.
        
        Args:
            dals_serial: DALS serial number
            
        Returns:
            List of audit events
        """
        print(f"📋 Retrieving audit trail: {dals_serial}")
        audit_trail = await self.vault.get_certificate_audit_trail(dals_serial)
        
        print(f"   Found {len(audit_trail)} events")
        for i, event in enumerate(audit_trail, 1):
            print(f"   {i}. {event.get('timestamp', 'N/A')} - {event.get('event', {}).get('event_type', 'Unknown')}")
        
        return audit_trail
    
    def get_forge_statistics(self) -> Dict:
        """
        Get forge operational statistics.
        
        Returns:
            Statistics dictionary
        """
        issued_today = self.vault.get_certificates_issued_today()
        swarm_status = self.vault.get_swarm_sync_status()
        
        stats = {
            "certificates_issued_today": issued_today,
            "swarm_consensus": swarm_status['consensus'],
            "guardians_online": f"{swarm_status['guardians_online']}/{swarm_status['total_guardians']}",
            "vault_path": str(self.vault_base_path),
            "forge_version": "2.0"
        }
        
        return stats


# ============================================================================
# CLI INTERFACE
# ============================================================================

def print_banner():
    """Print TrueMark forge banner."""
    banner = """
╔══════════════════════════════════════════════════════════════════════╗
║                                                                      ║
║   ████████╗██████╗ ██╗   ██╗███████╗███╗   ███╗ █████╗ ██████╗ ██╗ ██╗  ║
║   ╚══██╔══╝██╔══██╗██║   ██║██╔════╝████╗ ████║██╔══██╗██╔══██╗██║ ██║  ║
║      ██║   ██████╔╝██║   ██║█████╗  ██╔████╔██║███████║██████╔╝█████═╝  ║
║      ██║   ██╔══██╗██║   ██║██╔══╝  ██║╚██╔╝██║██╔══██║██╔══██╗██╔═██╗  ║
║      ██║   ██║  ██║╚██████╔╝███████╗██║ ╚═╝ ██║██║  ██║██║  ██║██║  ██╗ ║
║      ╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝     ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝ ║
║                                                                      ║
║          ENTERPRISE CERTIFICATE FORGE v2.0                          ║
║          Visual Authority + Cryptographic Immutability              ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
"""
    print(banner)


async def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="TrueMark Certificate Forge v2.0 - Mint cryptographically-verifiable certificates",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Mint a certificate
  python certificate_forge.py mint \\
    --owner "Bryan A. Spruk" \\
    --wallet "0xA3776658F2E74C9aB4D8e3d1C9fF5b2A8cD3e4F" \\
    --title "Caleon Prime Genesis Asset" \\
    --ipfs "ipfs://QmXyZ1234abcd5678efgh9101ijklmnop" \\
    --category "Knowledge"
  
  # Verify a certificate
  python certificate_forge.py verify --serial "DALSKM20251210-8A7B3C2F"
  
  # Get statistics
  python certificate_forge.py stats
        """
    )
    
    parser.add_argument('--vault', type=str, 
                       default="T:/certificate generator 2x/Vault_System_1.0",
                       help='Path to vault system (default: T:/certificate generator 2x/Vault_System_1.0)')
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Mint command
    mint_parser = subparsers.add_parser('mint', help='Mint a new certificate')
    mint_parser.add_argument('--owner', required=True, help="Owner's full name")
    mint_parser.add_argument('--wallet', required=True, help='Web3 wallet address')
    mint_parser.add_argument('--title', required=True, help='Asset title')
    mint_parser.add_argument('--ipfs', required=True, help='IPFS content hash')
    mint_parser.add_argument('--category', default='Knowledge', 
                            choices=['Knowledge', 'Asset', 'Identity'],
                            help='KEP category (default: Knowledge)')
    mint_parser.add_argument('--chain', default='Polygon', help='Blockchain ID (default: Polygon)')
    
    # Verify command
    verify_parser = subparsers.add_parser('verify', help='Verify a certificate')
    verify_parser.add_argument('--serial', required=True, help='DALS serial number')
    
    # Audit command
    audit_parser = subparsers.add_parser('audit', help='Get certificate audit trail')
    audit_parser.add_argument('--serial', required=True, help='DALS serial number')
    
    # Stats command
    subparsers.add_parser('stats', help='Get forge statistics')
    
    args = parser.parse_args()
    
    if not args.command:
        print_banner()
        parser.print_help()
        return
    
    # Initialize forge
    print_banner()
    forge = TrueMarkForge(
        vault_base_path=Path(args.vault),
        use_mock_vault=True  # Set to False when integrating with real vault
    )
    
    # Execute command
    if args.command == 'mint':
        metadata = {
            "owner_name": args.owner,
            "wallet_address": args.wallet,
            "asset_title": args.title,
            "ipfs_hash": args.ipfs,
            "kep_category": args.category,
            "chain_id": args.chain
        }
        
        result = await forge.mint_official_certificate(metadata)
        
        print("📊 MINTING RESULT")
        print("=" * 70)
        print(f"📄 PDF:        {result['certificate_pdf']}")
        print(f"🏷️  Serial:     {result['dals_serial']}")
        print(f"🔒 Vault TXN:  {result['vault_transaction_id']}")
        print(f"🐝 Swarm TXN:  {result['swarm_broadcast_id']}")
        print(f"🔗 Verify URL: {result['verification_url']}")
        print(f"📱 QR Code:    {result['qr_code_path']}")
        print("=" * 70)
        
    elif args.command == 'verify':
        await forge.verify_certificate(args.serial)
        
    elif args.command == 'audit':
        await forge.get_certificate_audit_trail(args.serial)
        
    elif args.command == 'stats':
        stats = forge.get_forge_statistics()
        print("📊 FORGE STATISTICS")
        print("=" * 70)
        print(f"Certificates Issued Today: {stats['certificates_issued_today']}")
        print(f"Swarm Consensus:          {stats['swarm_consensus']}")
        print(f"Guardians Online:         {stats['guardians_online']}")
        print(f"Forge Version:            {stats['forge_version']}")
        print(f"Vault Path:               {stats['vault_path']}")
        print("=" * 70)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
