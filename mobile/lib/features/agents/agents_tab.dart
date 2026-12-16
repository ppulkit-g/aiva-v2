import 'package:flutter/material.dart';
import '../../core/api_client.dart';
import '../call/call_screen.dart';

class AgentsTab extends StatefulWidget {
  const AgentsTab({super.key});

  @override
  State<AgentsTab> createState() => _AgentsTabState();
}

class _AgentsTabState extends State<AgentsTab> {
  List<dynamic> _agents = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _loadAgents();
  }

  Future<void> _loadAgents() async {
    setState(() => _loading = true);
    try {
      final data = await ApiClient.get('/agents');
      if (mounted && data is List) {
        setState(() => _agents = data);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text("Failed to load agents: $e")),
        );
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _startCall(String agentId, String agentName) async {
    try {
      final session = await ApiClient.post('/calls/start', {'agent_id': agentId});
      if (!mounted) return;
      await Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => CallScreen(
            serverUrl: session['server_url'],
            token: session['token'],
            callerName: agentName,
            modality: session['modality'] ?? 'audio',
          ),
        ),
      );
      _loadAgents(); // Refresh in case BYOA onboarding created a new agent
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Could not start call: $e")),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Center(child: CircularProgressIndicator());
    }

    return RefreshIndicator(
      onRefresh: _loadAgents,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          ElevatedButton.icon(
            style: ElevatedButton.styleFrom(
              backgroundColor: Colors.greenAccent.shade700,
              foregroundColor: Colors.white,
              padding: const EdgeInsets.symmetric(vertical: 14),
            ),
            onPressed: () => _startCall("byoa-onboarding", "BYOA Onboarding Guide"),
            icon: const Icon(Icons.screen_share),
            label: const Text(
              "Add BYOA Agent (Video + Screen Share)",
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
          ),
          const SizedBox(height: 16),
          ..._agents.map((a) {
            final isVideo = a['modality'] == 'video_screenshare';
            return Card(
              color: const Color(0xFF161920),
              margin: const EdgeInsets.only(bottom: 12),
              child: ListTile(
                leading: CircleAvatar(
                  backgroundColor: isVideo ? Colors.indigo : Colors.teal,
                  child: Icon(
                    isVideo ? Icons.videocam : Icons.phone,
                    color: Colors.white,
                  ),
                ),
                title: Text(a['name'] ?? '', style: const TextStyle(color: Colors.white)),
                subtitle: Text(
                  a['description'] ?? '',
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(color: Colors.white60, fontSize: 12),
                ),
                trailing: IconButton(
                  icon: const Icon(Icons.call, color: Colors.greenAccent),
                  onPressed: () => _startCall(a['id'], a['name']),
                ),
              ),
            );
          }),
        ],
      ),
    );
  }
}