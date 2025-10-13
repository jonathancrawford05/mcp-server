"""
Gradio UI for Ollama MCP Bridge
"""
import asyncio
import logging
from typing import List, Tuple, Optional
from concurrent.futures import ThreadPoolExecutor
import threading
import gradio as gr

from .bridge import OllamaMCPBridge, create_bridge
from .config import BridgeConfig

logger = logging.getLogger(__name__)


def run_async_in_thread(coro):
    """Run an async coroutine in a new thread with its own event loop"""
    result = [None]
    exception = [None]
    
    def run_in_thread():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result[0] = loop.run_until_complete(coro)
            # Give pending callbacks time to complete
            loop.run_until_complete(asyncio.sleep(0.1))
        except Exception as e:
            exception[0] = e
            logger.error(f"Exception in thread: {e}", exc_info=True)
        finally:
            # Cancel all remaining tasks
            pending = asyncio.all_tasks(loop)
            for task in pending:
                task.cancel()
            # Let cancellations complete
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.close()
    
    thread = threading.Thread(target=run_in_thread)
    thread.start()
    thread.join(timeout=300)  # 5 minute timeout
    
    if thread.is_alive():
        logger.error("Thread did not complete within timeout")
        raise TimeoutError("Async operation timed out")
    
    if exception[0]:
        raise exception[0]
    
    return result[0]


class BridgeUI:
    """Gradio-based UI for the Ollama MCP Bridge"""
    
    def __init__(self, bridge: Optional[OllamaMCPBridge] = None):
        """
        Initialize the UI
        
        Args:
            bridge: Pre-initialized bridge instance. If None, creates new one.
        """
        self.bridge = None
        self._bridge_lock = threading.Lock()
        self._current_model = None
        self._bridge_thread_id = None  # Track which thread owns the bridge
    
    async def _initialize_bridge(self, model: str):
        """Initialize bridge with selected model - must be called in the thread that will use it"""
        current_thread_id = threading.get_ident()
        
        # Check if bridge exists and is for the same model AND same thread
        if (self.bridge is not None and 
            self._current_model == model and 
            self._bridge_thread_id == current_thread_id):
            logger.info(f"Reusing existing bridge for model {model} in thread {current_thread_id}")
            return self.bridge
        
        # Need to create new bridge
        if self.bridge is not None:
            logger.info(f"Cleaning up old bridge (model change or thread change)")
            try:
                await self.bridge.cleanup()
            except Exception as e:
                logger.warning(f"Error cleaning up old bridge: {e}")
        
        logger.info(f"Initializing NEW bridge in thread {current_thread_id} for model: {model}")
        config = BridgeConfig.default()
        config.ollama_model = model
        self.bridge = await create_bridge(config)
        self._current_model = model
        self._bridge_thread_id = current_thread_id
        
        logger.info(f"Bridge initialized with model: {model}")
        return self.bridge
    
    def chat(
        self, 
        message: str, 
        history: List[dict],  # Now expects messages format
        model: str
    ) -> Tuple[str, List[dict]]:
        """
        Handle chat message (sync wrapper for async chat)
        
        Args:
            message: User message
            history: Chat history as list of message dicts with 'role' and 'content'
            model: Selected model name
            
        Returns:
            Empty string (for message box) and updated history
        """
        logger.info(f"UI: Received message: {message[:50]}...")
        logger.info(f"UI: History length: {len(history)}")
        logger.info(f"UI: Model: {model}")
        
        if not message.strip():
            return "", history
        
        try:
            logger.info("UI: Calling async bridge in thread...")
            
            # Run async code in a separate thread with its own event loop
            response = run_async_in_thread(
                self._chat_async(message, history, model)
            )
            
            logger.info(f"UI: Got response from bridge, length: {len(response)} chars")
            logger.debug(f"UI: Response preview: {response[:200]}...")
            
            # Update history with user message and assistant response
            new_history = history + [
                {"role": "user", "content": message},
                {"role": "assistant", "content": response}
            ]
            
            logger.info(f"UI: Returning new history with {len(new_history)} messages")
            return "", new_history
            
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            logger.error(f"UI: Exception in chat: {error_msg}", exc_info=True)
            new_history = history + [
                {"role": "user", "content": message},
                {"role": "assistant", "content": f"❌ {error_msg}"}
            ]
            return "", new_history
    
    async def _chat_async(self, message: str, messages: List[dict], model: str) -> str:
        """Async chat implementation"""
        logger.info(f"_chat_async: Initializing bridge for model {model}")
        await self._initialize_bridge(model)
        logger.info(f"_chat_async: Bridge ready, calling chat")
        result = await self.bridge.chat(message, messages)
        logger.info(f"_chat_async: Got result, length {len(result)}")
        return result
    
    def get_available_tools(self, model: str) -> str:
        """Get list of available tools"""
        try:
            logger.info(f"UI: Getting tools for model {model}")
            
            # Run async in thread
            tools_result = run_async_in_thread(self._get_tools_async(model))
            
            logger.info(f"UI: Got {len(tools_result.split('•')) - 1} tools")
            return tools_result
            
        except Exception as e:
            error_msg = f"Error loading tools: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return error_msg
    
    async def _get_tools_async(self, model: str) -> str:
        """Async implementation of getting tools"""
        # Create a fresh temporary bridge just for listing tools
        # This ensures it's created in the correct thread/event loop
        logger.info(f"Creating temporary bridge to list tools for {model}")
        config = BridgeConfig.default()
        config.ollama_model = model
        temp_bridge = await create_bridge(config)
        
        try:
            tools = temp_bridge.list_available_tools()
            
            if not tools:
                return "No tools available"
            
            tool_list = ["📋 **Available Tools:**", ""]
            for tool_name in tools:
                description = temp_bridge.get_tool_description(tool_name)
                tool_list.append(f"• **{tool_name}**: {description}")
            
            return "\n".join(tool_list)
        finally:
            # Clean up temporary bridge
            try:
                await temp_bridge.cleanup()
            except Exception as e:
                logger.debug(f"Error cleaning up temporary bridge: {e}")
    
    def launch(
        self, 
        share: bool = False, 
        server_name: str = "127.0.0.1",
        server_port: int = 7860
    ):
        """
        Launch the Gradio interface
        
        Args:
            share: Whether to create a public share link
            server_name: Server host address
            server_port: Server port
        """
        
        # Get available Ollama models
        try:
            import ollama
            client = ollama.Client()
            models_list = client.list()
            # models_list is a dict-like response: {'models': [...]}
            models = models_list.get('models', []) if hasattr(models_list, 'get') else getattr(models_list, 'models', [])
            available_models = [m.get('model', m.get('name', '')) if isinstance(m, dict) else m.model for m in models]
            
            # Filter for function-calling capable models
            recommended_models = [
                m for m in available_models 
                if any(x in m.lower() for x in ["llama3", "llama3.1", "llama3.2", "qwen", "mistral", "command"])
            ]
            
            if not recommended_models:
                recommended_models = available_models[:5]  # Take first 5 if no recommended
            
            default_model = "llama3.1:latest" if "llama3.1:latest" in recommended_models else recommended_models[0]
            
        except Exception as e:
            logger.warning(f"Could not fetch Ollama models: {e}")
            recommended_models = ["llama3.1", "llama3.1:latest", "llama3.2", "qwen2.5:7b"]
            default_model = "llama3.1:latest"
        
        # Create Gradio interface
        with gr.Blocks(
            title="🦙 Ollama MCP Chat",
            theme=gr.themes.Soft()
        ) as demo:
            gr.Markdown(
                """
                # 🦙 Ollama MCP Chat
                
                Chat with your local Ollama models enhanced with MCP tools:
                - 📁 **Filesystem**: Read/write files in your project directory
                - 🧠 **Memory**: Store and retrieve information across sessions
                - 📚 **Docs**: Search documentation for various libraries
                """
            )
            
            with gr.Row():
                with gr.Column(scale=3):
                    chatbot = gr.Chatbot(
                        label="Conversation",
                        height=500,
                        bubble_full_width=False,
                        type="messages"  # Use openai-style format
                    )
                    
                    with gr.Row():
                        msg = gr.Textbox(
                            placeholder="Ask me anything... I have access to your files, memory, and documentation!",
                            label="Message",
                            scale=9
                        )
                        submit = gr.Button("Send", variant="primary", scale=1)
                    
                    gr.Examples(
                        examples=[
                            "List the files in my current directory",
                            "Search my memory for Python tips",
                            "Look up FastAPI documentation about middleware",
                            "Create a new file called test.txt with 'Hello World'",
                            "What did we discuss last time?"
                        ],
                        inputs=msg
                    )
                
                with gr.Column(scale=1):
                    model_dropdown = gr.Dropdown(
                        choices=recommended_models,
                        value=default_model,
                        label="🤖 Model",
                        info="Select an Ollama model"
                    )
                    
                    tools_display = gr.Markdown(
                        value="Loading tools...",
                        label="Available Tools"
                    )
                    
                    clear = gr.Button("🗑️ Clear Chat")
                    
                    gr.Markdown(
                        """
                        ---
                        ### ℹ️ Tips
                        
                        - Use natural language
                        - Ask about files, memories, or docs
                        - Tools are called automatically
                        - Conversation has context
                        """
                    )
            
            # Event handlers
            def on_model_change(model):
                return self.get_available_tools(model)
            
            model_dropdown.change(
                fn=on_model_change,
                inputs=[model_dropdown],
                outputs=[tools_display]
            )
            
            submit_event = msg.submit(
                fn=self.chat,
                inputs=[msg, chatbot, model_dropdown],
                outputs=[msg, chatbot]
            )
            
            submit.click(
                fn=self.chat,
                inputs=[msg, chatbot, model_dropdown],
                outputs=[msg, chatbot]
            )
            
            clear.click(
                fn=lambda: ([], ""),  # Return empty list for messages format
                outputs=[chatbot, msg]
            )
            
            # Load tools on startup
            demo.load(
                fn=on_model_change,
                inputs=[model_dropdown],
                outputs=[tools_display]
            )
        
        # Launch
        logger.info(f"Launching UI at http://{server_name}:{server_port}")
        demo.launch(
            share=share,
            server_name=server_name,
            server_port=server_port
        )


def launch_ui(
    bridge: Optional[OllamaMCPBridge] = None,
    share: bool = False,
    server_name: str = "127.0.0.1",
    server_port: int = 7860
):
    """
    Launch the Gradio UI
    
    Args:
        bridge: Pre-initialized bridge instance
        share: Whether to create a public share link
        server_name: Server host address
        server_port: Server port
    """
    ui = BridgeUI(bridge)
    ui.launch(share=share, server_name=server_name, server_port=server_port)
