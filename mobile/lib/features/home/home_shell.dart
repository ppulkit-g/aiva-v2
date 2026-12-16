import 'package:flutter/material.dart';
import '../../core/api_client.dart';
import '../../core/callkit_service.dart';
import '../agents/agents_tab.dart';
import '../call/call_screen.dart';
import '../history/history_tab.dart';
import '../integrations/integrations_tab.dart';
import '../schedules/schedules_tab.dart';

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;

  static const _tabs = [
    AgentsTab(),
    HistoryTab(),
    SchedulesTab(),
    IntegrationsTab(),
  ];

  static const _titles = ["Agents", "Call History", "Schedules", "Integrations"];

  @override
  void initState() {
    super.initState();
    _bootstrap();
  }

  Future<void> _bootstrap() async {
    await CallKitService.initialize(
      onCallAccepted: (payload) async {
        if (!mounted) return;
        await Navigator.of(context).push(
          MaterialPageRoute(
            builder: (_) => CallScreen(
              serverUrl: payload.serverUrl,
              token: payload.token,
              callerName: payload.callerName,
              modality: payload.modality,
            ),
          ),
        );
      },
    );
    await _checkOnboarding();
  }

  Future<void> _checkOnboarding() async {
    try {
      await CallKitService.syncDeviceToken();
      final me = await ApiClient.get('/auth/me');
      if (me is Map && me['has_gemini_key'] == false) {
        await ApiClient.post('/calls/ring-now', {
          'agent_id': 'byoa-onboarding',
          'reason': "Welcome to AIVA! Let's set up your Gemini API key.",
        });
      }
    } catch (e) {
      debugPrint('[ONBOARDING_CHECK_ERROR]: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F1115),
      appBar: AppBar(
        backgroundColor: const Color(0xFF161920),
        title: Text(_titles[_index], style: const TextStyle(color: Colors.white)),
      ),
      body: _tabs[_index],
      bottomNavigationBar: BottomNavigationBar(
        backgroundColor: const Color(0xFF161920),
        selectedItemColor: Colors.greenAccent,
        unselectedItemColor: Colors.white54,
        type: BottomNavigationBarType.fixed,
        currentIndex: _index,
        onTap: (i) => setState(() => _index = i),
        items: const [
          BottomNavigationBarItem(icon: Icon(Icons.smart_toy), label: "Agents"),
          BottomNavigationBarItem(icon: Icon(Icons.history), label: "History"),
          BottomNavigationBarItem(icon: Icon(Icons.schedule), label: "Schedules"),
          BottomNavigationBarItem(icon: Icon(Icons.extension), label: "Integrations"),
        ],
      ),
    );
  }
}