import os
import torch
from logs.logger import logger

class VoiceAuthenticator:
    _instance = None
    
    def __init__(self):
        self.model = None
        self.owner_embedding = None
        self.embedding_path = os.path.join("database", "owner_voice.pt")
        self.similarity_threshold = 0.5  # Adjust based on false accept/reject rate
        
        # Ensure database directory exists
        os.makedirs("database", exist_ok=True)
        
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def load_model(self):
        """Lazy load the SpeechBrain ECAPA-TDNN model"""
        if self.model is not None:
            return
            
        logger.info("Loading Voice Biometrics model (SpeechBrain)...")
        from speechbrain.inference.speaker import EncoderClassifier
        try:
            # Using a lightweight pre-trained model for speaker verification
            self.model = EncoderClassifier.from_hparams(
                source="speechbrain/spkrec-ecapa-voxceleb", 
                savedir="database/tmp_model"
            )
            # Load owner embedding if it exists
            if os.path.exists(self.embedding_path):
                self.owner_embedding = torch.load(self.embedding_path)
                logger.info("Owner voice profile loaded.")
            else:
                logger.warning("No owner voice profile found. Run register_voice.py!")
        except Exception as e:
            logger.error(f"Failed to load Voice Biometrics model: {e}")

    def verify_audio(self, wav_io) -> bool:
        """Compares the incoming wav_io buffer against the owner's voice."""
        if not self.model or self.owner_embedding is None:
            logger.warning("Voice Biometrics active but no model/profile found. Assuming verified for safety.")
            return True
            
        try:
            import torchaudio
            
            # Reset buffer pointer
            wav_io.seek(0)
            
            # Load the audio tensor from the in-memory wav file
            signal, fs = torchaudio.load(wav_io)
            
            # SpeechBrain expects 16kHz
            if fs != 16000:
                resampler = torchaudio.transforms.Resample(fs, 16000)
                signal = resampler(signal)
            
            # Extract embedding for incoming audio
            with torch.no_grad():
                embeddings = self.model.encode_batch(signal)
                
            # Compare using cosine similarity
            from torch.nn.functional import cosine_similarity
            similarity = cosine_similarity(embeddings.squeeze(1), self.owner_embedding.squeeze(1))
            score = similarity.item()
            
            logger.info(f"Voice Biometrics Similarity Score: {score:.2f}")
            
            if score >= self.similarity_threshold:
                return True
            else:
                logger.warning("Voice Biometrics: UNAUTHORIZED VOICE DETECTED.")
                return False
                
        except Exception as e:
            logger.error(f"Error in voice verification: {e}")
            return True # Fallback to True if error happens so we don't break the bot completely

    def register_voice(self, wav_path):
        """Used by the registration script to generate the embedding."""
        self.load_model()
        if not self.model:
            return False
            
        try:
            import torchaudio
            signal, fs = torchaudio.load(wav_path)
            if fs != 16000:
                resampler = torchaudio.transforms.Resample(fs, 16000)
                signal = resampler(signal)
                
            with torch.no_grad():
                self.owner_embedding = self.model.encode_batch(signal)
                
            torch.save(self.owner_embedding, self.embedding_path)
            logger.info("Voice profile successfully saved!")
            return True
        except Exception as e:
            logger.error(f"Error registering voice: {e}")
            return False
