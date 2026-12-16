import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/material.dart';
import 'package:google_sign_in/google_sign_in.dart';
import '../../core/api_client.dart';
import '../../core/callkit_service.dart';

class IntegrationsTab extends StatefulWidget {
  const IntegrationsTab({super.key});

  @override
  State<IntegrationsTab> createState() => _IntegrationsTabState();
}

class _IntegrationsTabState extends State<IntegrationsTab> {
  bool _gmailConnected = false;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _fetchStatus();
  }

  Future<void> _fetchStatus() async {
    try {
      final res = await ApiClient.get('/auth/gmail/status');
      if (mounted) setState(() => _gmailConnected = res['connected'] == true);
    } catch (_) {}
  }

  Future<void> _toggleGmail(bool enable) async {
    setState(() => _busy = true);
    try {
      if (enable) {
        final googleUser = await GoogleSignIn.instance.authenticate();
        final serverAuth = await googleUser.authorizationClient.authorizeServer(
          const [
            'email',
            'https://www.googleapis.com/auth/gmail.modify',
            'https://www.googleapis.com/auth/gmail.send',
          ],
        );
        final authCode = serverAuth?.serverAuthCode;
        if (authCode == null || authCode.isEmpty) {
          throw Exception("Permission cancelled or no auth code returned");
        }
        await ApiClient.post('/auth/gmail/connect', {'server_auth_code': authCode});
        if (mounted) setState(() => _gmailConnected = true);
      } else {
        await ApiClient.post('/auth/gmail/disconnect');
        if (mounted) setState(() => _gmailConnected = false);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text("Gmail error: $e")),
        );
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _signOut() async {
    await CallKitService.unregisterCurrentDevice();
    await GoogleSignIn.instance.signOut();
    await FirebaseAuth.instance.signOut();
  }

  @override
  Widget build(BuildContext context) {
    final email = FirebaseAuth.instance.currentUser?.email ?? '';
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          color: const Color(0xFF161920),
          child: SwitchListTile(
            secondary: const Icon(Icons.mail_outline, color: Colors.white70),
            title: const Text("Gmail MCP Access", style: TextStyle(color: Colors.white)),
            subtitle: const Text(
              "Allow agents to read and send emails on your behalf",
              style: TextStyle(color: Colors.white54, fontSize: 12),
            ),
            activeColor: Colors.greenAccent,
            value: _gmailConnected,
            onChanged: _busy ? null : _toggleGmail,
          ),
        ),
        const SizedBox(height: 24),
        ListTile(
          title: Text("Signed in as $email", style: const TextStyle(color: Colors.white70)),
          trailing: TextButton.icon(
            onPressed: _signOut,
            icon: const Icon(Icons.logout, color: Colors.redAccent),
            label: const Text("Sign Out", style: TextStyle(color: Colors.redAccent)),
          ),
        ),
      ],
    );
  }
}