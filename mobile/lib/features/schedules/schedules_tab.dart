import 'package:flutter/material.dart';
import '../../core/api_client.dart';

class SchedulesTab extends StatefulWidget {
  const SchedulesTab({super.key});

  @override
  State<SchedulesTab> createState() => _SchedulesTabState();
}

class _SchedulesTabState extends State<SchedulesTab> {
  List<dynamic> _schedules = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await ApiClient.get('/schedules');
      if (mounted && data is List) setState(() => _schedules = data);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _addDaily() async {
    final picked = await showTimePicker(
      context: context,
      initialTime: const TimeOfDay(hour: 9, minute: 0),
    );
    if (picked == null) return;
    final hh = picked.hour.toString().padLeft(2, '0');
    final mm = picked.minute.toString().padLeft(2, '0');
    await ApiClient.post('/schedules/daily', {
      'agent_id': 'chief-of-staff',
      'time_of_day': '$hh:$mm',
      'reason': 'Daily briefing',
    });
    _load();
  }

  Future<void> _delete(String id) async {
    await ApiClient.delete('/schedules/$id');
    _load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F1115),
      floatingActionButton: FloatingActionButton(
        backgroundColor: Colors.greenAccent.shade700,
        onPressed: _addDaily,
        child: const Icon(Icons.add_alarm, color: Colors.white),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView.builder(
              padding: const EdgeInsets.all(12),
              itemCount: _schedules.length,
              itemBuilder: (_, idx) {
                final s = _schedules[idx];
                return Card(
                  color: const Color(0xFF161920),
                  child: ListTile(
                    title: Text(
                      "${s['agent_id']} (${s['repeat']})",
                      style: const TextStyle(color: Colors.white),
                    ),
                    subtitle: Text(
                      s['time_of_day'] ?? s['run_at'] ?? '',
                      style: const TextStyle(color: Colors.white60),
                    ),
                    trailing: IconButton(
                      icon: const Icon(Icons.delete_outline, color: Colors.redAccent),
                      onPressed: () => _delete(s['id']),
                    ),
                  ),
                );
              },
            ),
    );
  }
}