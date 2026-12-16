import 'dart:convert';
import 'package:floating/floating.dart';
import 'package:flutter/material.dart';
import 'package:livekit_client/livekit_client.dart' hide ConnectionState;
import 'package:permission_handler/permission_handler.dart';
import '../../core/api_client.dart';
import '../../core/callkit_service.dart';
import '../../core/screen_share_service.dart';

class CallScreen extends StatefulWidget {
  final String serverUrl;
  final String token;
  final String callerName;
  final String modality; // "audio" | "video_screenshare"

  const CallScreen({
    super.key,
    required this.serverUrl,
    required this.token,
    required this.callerName,
    required this.modality,
  });

  @override
  State<CallScreen> createState() => _CallScreenState();
}

class _CallScreenState extends State<CallScreen> with WidgetsBindingObserver {
  final Floating _pip = Floating();

  Room? _room;
  EventsListener<RoomEvent>? _listener;

  bool _connecting = true;
  bool _muted = false;
  bool _cameraOn = false;
  bool _screenSharing = false;
  bool _isClosing = false;
  String? _workflowBanner;

  final List<({String sender, String text})> _transcripts = [];

  bool get _isVideoModality => widget.modality == "video_screenshare";

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _connect();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _cleanup();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.inactive && _screenSharing && !_isClosing) {
      _enterPiP();
    }
  }

  Future<void> _enterPiP() async {
    try {
      final available = await _pip.isPipAvailable;
      if (available) {
        await _pip.enable(const ImmediatePiP(aspectRatio: Rational(9, 12)));
      }
    } catch (e) {
      debugPrint('[PIP_ERROR]: $e');
    }
  }

  void _closeScreen() {
    if (_isClosing || !mounted) return;
    _isClosing = true;
    if (Navigator.of(context).canPop()) {
      Navigator.of(context).pop();
    }
  }

  Future<void> _connect() async {
    try {
      await Permission.microphone.request();
      if (_isVideoModality) {
        await Permission.camera.request();
      }

      final room = Room();
      _listener = room.createListener();

      _listener!.on<DataReceivedEvent>((event) {
        if (event.topic != "ui_events" || !mounted) return;
        final decoded = jsonDecode(utf8.decode(event.data));
        if (decoded is! Map) return;

        final type = decoded["type"]?.toString() ?? "";
        final payload = decoded["payload"] is Map ? decoded["payload"] as Map : const {};

        if (type == "TRANSCRIPT") {
          setState(() {
            _transcripts.add((
              sender: payload["sender"]?.toString() ?? "ai",
              text: payload["text"]?.toString() ?? "",
            ));
          });
        } else if (type == "WORKFLOW_STATUS") {
          final state = payload["state"]?.toString() ?? "";
          final result = payload["result"]?.toString();
          setState(() {
            _workflowBanner = state == "running"
                ? "Running ADK workflow (${payload['workflow']})..."
                : (result ?? "Workflow completed");
          });
        } else if (type == "CALL_ENDED") {
          _hangUp();
        }
      });

      _listener!.on<RoomDisconnectedEvent>((_) {
        _closeScreen();
      });

      await room.connect(widget.serverUrl, widget.token);
      await room.localParticipant?.setMicrophoneEnabled(true);
      await Hardware.instance.setSpeakerphoneOn(true);

      if (!mounted) return;
      setState(() {
        _room = room;
        _connecting = false;
      });
    } catch (e, st) {
      debugPrint("[CALL_CONNECT_ERROR]: $e\n$st");
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Call failed: $e")),
      );
      _closeScreen();
    }
  }

  Future<void> _toggleMute() async {
    final lp = _room?.localParticipant;
    if (lp == null) return;
    final next = !_muted;
    await lp.setMicrophoneEnabled(!next);
    setState(() => _muted = next);
  }

  Future<void> _toggleCamera() async {
    final lp = _room?.localParticipant;
    if (lp == null) return;
    final next = !_cameraOn;
    await lp.setCameraEnabled(next);
    setState(() => _cameraOn = next);
  }

  Future<void> _toggleScreenShare() async {
    final lp = _room?.localParticipant;
    if (lp == null) return;
    final next = !_screenSharing;
    try {
      if (next) {
        await ScreenShareService.start();
        await lp.setScreenShareEnabled(true, captureScreenAudio: false);
      } else {
        await lp.setScreenShareEnabled(false);
        await ScreenShareService.stop();
      }
      if (mounted) setState(() => _screenSharing = next);
    } catch (e) {
      await ScreenShareService.stop();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Screen share error: $e")),
      );
    }
  }

  Future<void> _showApiKeySheet() async {
    final controller = TextEditingController();
    bool saving = false;
    String? errorText;

    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: const Color(0xFF161920),
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) => Padding(
          padding: EdgeInsets.only(
            left: 20,
            right: 20,
            top: 20,
            bottom: MediaQuery.of(ctx).viewInsets.bottom + 24,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                "Paste Gemini API Key",
                style: TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              const Text(
                "Your key is validated and stored securely for your account only.",
                style: TextStyle(color: Colors.white60, fontSize: 13),
              ),
              const SizedBox(height: 16),
              TextField(
                controller: controller,
                obscureText: true,
                style: const TextStyle(color: Colors.white),
                decoration: InputDecoration(
                  hintText: "AIza...",
                  hintStyle: const TextStyle(color: Colors.white38),
                  errorText: errorText,
                  filled: true,
                  fillColor: const Color(0xFF0F1115),
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                ),
              ),
              const SizedBox(height: 16),
              ElevatedButton(
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.greenAccent.shade700,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 14),
                ),
                onPressed: saving
                    ? null
                    : () async {
                        final key = controller.text.trim();
                        if (key.isEmpty) {
                          setSheetState(() => errorText = "Please paste your API key");
                          return;
                        }
                        setSheetState(() {
                          saving = true;
                          errorText = null;
                        });
                        try {
                          await ApiClient.post('/auth/gemini-key', {'api_key': key});
                          if (!ctx.mounted) return;
                          Navigator.of(ctx).pop();
                          if (mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text("Gemini API key saved! You're all set."),
                                backgroundColor: Colors.green,
                              ),
                            );
                          }
                        } catch (e) {
                          setSheetState(() {
                            saving = false;
                            errorText = "Invalid key or server error. Try again.";
                          });
                        }
                      },
                child: Text(saving ? "Validating..." : "Validate & Save Key"),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _cleanup() async {
    await ScreenShareService.stop();
    try {
      await _listener?.dispose();
    } catch (_) {}
    try {
      await _room?.disconnect();
      await _room?.dispose();
    } catch (_) {}
    await CallKitService.endAllCallUi();
  }

  Future<void> _hangUp() async {
    await _cleanup();
    _closeScreen();
  }

  Widget _buildPiPView() {
    return Scaffold(
      backgroundColor: const Color(0xFF0F1115),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const CircleAvatar(
              radius: 26,
              backgroundColor: Colors.greenAccent,
              child: Icon(Icons.support_agent, color: Colors.black, size: 30),
            ),
            const SizedBox(height: 8),
            Text(
              widget.callerName,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 4),
            const Text(
              "Watching screen...",
              style: TextStyle(color: Colors.greenAccent, fontSize: 10),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildFullCallView() {
    return Scaffold(
      backgroundColor: const Color(0xFF0F1115),
      appBar: AppBar(
        backgroundColor: const Color(0xFF161920),
        automaticallyImplyLeading: false,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(widget.callerName, style: const TextStyle(color: Colors.white, fontSize: 17)),
            Text(
              _connecting
                  ? "Connecting..."
                  : (_screenSharing ? "Sharing screen" : "Connected (${widget.modality})"),
              style: const TextStyle(color: Colors.greenAccent, fontSize: 12),
            ),
          ],
        ),
        actions: [
          if (_isVideoModality)
            TextButton.icon(
              onPressed: _showApiKeySheet,
              icon: const Icon(Icons.key, color: Colors.greenAccent, size: 18),
              label: const Text("Save Key", style: TextStyle(color: Colors.greenAccent)),
            ),
        ],
      ),
      body: Column(
        children: [
          if (_workflowBanner != null)
            Container(
              width: double.infinity,
              color: Colors.indigo.shade900,
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
              child: Text(
                _workflowBanner!,
                style: const TextStyle(color: Colors.white, fontSize: 13),
              ),
            ),
          Expanded(
            child: _transcripts.isEmpty
                ? Center(
                    child: Text(
                      _connecting ? "Joining room..." : "Listening...",
                      style: const TextStyle(color: Colors.white54, fontSize: 16),
                    ),
                  )
                : ListView.builder(
                    padding: const EdgeInsets.all(16),
                    itemCount: _transcripts.length,
                    itemBuilder: (_, idx) {
                      final item = _transcripts[idx];
                      final isUser = item.sender == "user";
                      return Align(
                        alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                        child: Container(
                          margin: const EdgeInsets.symmetric(vertical: 4),
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: isUser ? Colors.blueAccent : const Color(0xFF1E222B),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Text(item.text, style: const TextStyle(color: Colors.white)),
                        ),
                      );
                    },
                  ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 24, horizontal: 16),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceEvenly,
              children: [
                FloatingActionButton(
                  heroTag: "mute",
                  backgroundColor: _muted ? Colors.amber : Colors.white24,
                  onPressed: _toggleMute,
                  child: Icon(_muted ? Icons.mic_off : Icons.mic, color: Colors.white),
                ),
                if (_isVideoModality) ...[
                  FloatingActionButton(
                    heroTag: "camera",
                    backgroundColor: _cameraOn ? Colors.blueAccent : Colors.white24,
                    onPressed: _toggleCamera,
                    child: Icon(
                      _cameraOn ? Icons.videocam : Icons.videocam_off,
                      color: Colors.white,
                    ),
                  ),
                  FloatingActionButton(
                    heroTag: "screen",
                    backgroundColor: _screenSharing ? Colors.green : Colors.white24,
                    onPressed: _toggleScreenShare,
                    child: Icon(
                      _screenSharing ? Icons.stop_screen_share : Icons.screen_share,
                      color: Colors.white,
                    ),
                  ),
                ],
                FloatingActionButton(
                  heroTag: "hangup",
                  backgroundColor: Colors.redAccent,
                  onPressed: _hangUp,
                  child: const Icon(Icons.call_end, color: Colors.white),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return PiPSwitcher(
      childWhenDisabled: _buildFullCallView(),
      childWhenEnabled: _buildPiPView(),
    );
  }
}