class APIDependencies:
    pipeline_manager = None
    state_manager = None

    @classmethod
    def set_pipeline_manager(cls, pipeline):
        cls.pipeline_manager = pipeline

    @classmethod
    def set_state_manager(cls, state):
        cls.state_manager = state
