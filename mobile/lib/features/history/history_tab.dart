import 'package:flutter/material.dart';
import '../../core/api_client.dart';

class HistoryTab extends StatefulWidget {
  const HistoryTab({super.key});

  @override
  State<HistoryTab> createState() => _HistoryTabState();
}

class _HistoryTabState extends State<HistoryTab> {
  List<dynamic> _sessions = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await ApiClient.get('/calls/history');
      if (mounted && data is List) setState(() => _sessions = data);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_sessions.isEmpty) {
      return const Center(
        child: Text("No calls yet.", style: TextStyle(color: Colors.white54)),
      );
    }

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.builder(
        padding: const EdgeInsets.all(12),
        itemCount: _sessions.length,
        itemBuilder: (_, idx) {
          final s = _sessions[idx];
          return Card(
            color: const Color(0xFF161920),
            child: ListTile(
              title: Text(
                s['agent_id'] ?? 'Agent',
                style: const TextStyle(color: Colors.white),
              ),
              subtitle: Text(
                "${s['status']} • ${s['started_at']}",
                style: const TextStyle(color: Colors.white54, fontSize: 12),
              ),
              trailing: const Icon(Icons.chevron_right, color: Colors.white54),
              onTap: () => Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => TranscriptDetailScreen(sessionId: s['session_id']),
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}

class TranscriptDetailScreen extends StatefulWidget {
  final String sessionId;
  const TranscriptDetailScreen({super.key, required this.sessionId});

  @override
  State<TranscriptDetailScreen> createState() => _TranscriptDetailScreenState();
}

class _TranscriptDetailScreenState extends State<TranscriptDetailScreen> {
  Map<String, dynamic>? _detail;

  @override
  void initState() {
    super.initState();
    ApiClient.get('/calls/${widget.sessionId}').then((d) {
      if (mounted && d is Map<String, dynamic>) setState(() => _detail = d);
    });
  }

  @override
  Widget build(BuildContext context) {
    final turns = (_detail?['turns'] as List?) ?? [];
    return Scaffold(
      backgroundColor: const Color(0xFF0F1115),
      appBar: AppBar(
        backgroundColor: const Color(0xFF161920),
        title: const Text("Call Transcript", style: TextStyle(color: Colors.white)),
      ),
      body: _detail == null
          ? const Center(child: CircularProgressIndicator())
          : ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: turns.length,
              itemBuilder: (_, idx) {
                final t = turns[idx];
                final role = t['role']?.toString() ?? '';
                return Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Text(
                    "[${role.toUpperCase()}]: ${t['content']}",
                    style: TextStyle(
                      color: role == 'tool' ? Colors.amberAccent : Colors.white,
                      fontSize: role == 'tool' ? 12 : 14,
                    ),
                  ),
                );
              },
            ),
    );
  }
}