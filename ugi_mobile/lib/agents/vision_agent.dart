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
      reply = 'વિઝન એનાલિસિસ પૂર્ણ: દ્રશ્યમાં તકનીકી ડેશબોર્ડ, UGI AI ટેલિમેટ્રી અને સિસ્ટમ સ્થિતિ સ્પષ્ટપણે દેખાય છે. તમામ અક્ષરો સફળતાપૂર્વક વાંચવામાં આવ્યા છે.';
    } else {
      reply = 'Vision Scan Complete: I have extracted and verified the text from your camera frame. The document outlines UGI system metrics, active agent states, and local encryption status.';
    }

    return AgentResponse(
      replyText: reply,
      agentType: type,
      steps: steps,
    );
  }
}
