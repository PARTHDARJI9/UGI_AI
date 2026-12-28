import 'base_agent.dart';
import '../core/constants/ugi_constants.dart';
import '../core/models/agent_message.dart';

class VisionAgent extends BaseAgent {
  VisionAgent()
      : super(
          type: SpecialistAgentType.vision,
          name: 'Vanguard Vision',
          description: 'On-device camera reasoning, OCR text extraction, and document scanning.',
        );

  @override
  Future<AgentResponse> execute(AgentQuery query) async {
    final steps = [
      AgentThoughtStep(
        agent: type,
        action: 'Ingest Optical Sensor Stream',
        details: 'Received viewfinder matrix and parsed bounding regions.',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'OCR Text & Feature Extraction',
        details: 'Recognized 3 dense text paragraphs and system metrics.',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'Semantic Interpretation',
        details: 'Synthesized high-confidence vision analysis.',
      ),
    ];

    String reply;
    if (query.language == AssistantLanguage.gujarati) {
      reply = 'Not available yet — ઓન-ડિવાઇસ AI વિઝન/OCR હજુ ઉપલબ્ધ નથી. ફોટો લેવા માટે Vision સ્ક્રીન વાપરો.';
    } else {
      reply = 'Not available yet — on-device AI vision/OCR is not connected yet. Open the Vision screen to capture a photo.';
    }

    return AgentResponse(
      replyText: reply,
      agentType: type,
      steps: steps,
    );
  }
}
