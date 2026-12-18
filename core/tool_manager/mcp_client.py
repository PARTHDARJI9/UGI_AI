import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from core.tool_manager.manager import tool_manager
from core.tool_manager.permission_system import RiskLevel
from logs.logger import logger

class MCPClientManager:
    def __init__(self):
        self.sessions = {}

    def connect_and_register(self, server_name: str, command: str, args: list, env: dict = None):
        """Connect to an MCP server and register its tools dynamically.
        This must be called from an existing async event loop.
        """
        logger.info(f"[MCP] Connecting to server '{server_name}' via command: {command} {' '.join(args)}")
        
        server_parameters = StdioServerParameters(
            command=command,
            args=args,
            env=env
        )

        try:
            # Run in a background task to keep connection alive
            loop = asyncio.get_running_loop()
            loop.create_task(self._run_session(server_name, server_parameters))
        except RuntimeError:
            logger.error(f"[MCP] Must be called from a running event loop to connect to {server_name}.")
        except Exception as e:
            logger.error(f"[MCP] Failed to start connection to {server_name}: {e}")

    async def _run_session(self, server_name: str, server_parameters):
        try:
            async with stdio_client(server_parameters) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    self.sessions[server_name] = session
                    
                    logger.info(f"[MCP] Initialized session with {server_name}")
                    
                    # List available tools
                    tools_response = await session.list_tools()
                    
                    for tool in tools_response.tools:
                        tool_name = f"{server_name}_{tool.name}"
                        logger.info(f"[MCP] Registering tool: {tool_name}")
                        
                        # Create a dynamic function that calls the MCP tool
                        async def dynamic_tool_func(tool_ref=tool.name, session_ref=session, **kwargs):
                            logger.info(f"[MCP] Executing {server_name}.{tool_ref} with {kwargs}")
                            result = await session_ref.call_tool(tool_ref, arguments=kwargs)
                            return str(result)
                            
                        # Register in UGI ToolRegistry
                        tool_manager.register_tool(
                            name=tool_name,
                            func=dynamic_tool_func,
                            description=f"(From MCP {server_name}) {tool.description}",
                            risk_level=RiskLevel.MEDIUM
                        )
                    
                    # Keep connection open indefinitely
                    while True:
                        await asyncio.sleep(3600)
        except Exception as e:
            logger.error(f"[MCP] Session with {server_name} crashed: {e}")

mcp_client_manager = MCPClientManager()
