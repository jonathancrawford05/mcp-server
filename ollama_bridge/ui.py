"""
Gradio UI for Ollama MCP Bridge
"""
import asyncio
import logging
from typing import List, Tuple, Optional
import gradio as gr

from .bridge import OllamaMCPBridge, create_bridge
from .config import BridgeConfig

logger = logging.getLogger(__name__)


class BridgeUI:
    """Gradio-based UI for the Ollama MCP Bridge"""
    
    def __init__(self, bridge: Optional[OllamaMCPBridge] = None):
        """
        Initialize the UI
        
        Args:
            bridge: Pre-initialized bridge instance. If None, creates new one.
        """
        self.bridge = bridge
        self._loop = None
    
    def _get_event_loop(self):
        """Get or create event loop for async operations"""
        if self._loop is None or self._loop.is_closed():
            try:
                self._loop = asyncio.get_event_loop()
            except RuntimeError:
                self._loop = asyncio.new_event_loop()
                asyncio.set_event_loop(self._loop)
        return self._loop
    
    async def _initialize_bridge(self, model: str):
        """Initialize bridge with selected model"""
        if self.bridge is None or self.bridge.config.ollama_model != model:
            if self.bridge:
                await self.bridge.cleanup()
            
            config = BridgeConfig.default()
            config.ollama_model = model
            self.bridge = await create_bridge(config)
            
            logger.info(f"Bridge initialized with model: {model}")
        
        return self.bridge
    
    def chat(
        self, 
        message: str, 
        history: List[Tuple[str, str]],
        model: str
    ) -> Tuple[str, List[Tuple[str, str]]]:
        """
        Handle chat message (sync wrapper for async chat)
        
        Args:
            message: User message
            history: Chat history as list of (user, assistant) tuples
            model: Selected model name
            
        Returns:
            Empty string (for message box) and updated history
        """
        if not message.strip():
            return "", history
        
        loop = self._get_event_loop()
        
        try:
            # Convert Gradio history to message format
            messages = []
            for user_msg, assistant_msg in history:
                messages.append({"role": "user", "content": user_msg})
                if assistant_msg:
                    messages.append({"role": "assistant", "content": assistant_msg})
            
            # Initialize bridge if needed and get response
            response = loop.run_until_complete(
                self._chat_async(message, messages, model)
            )
            
            # Update history
            history.append((message, response))
            
            return "", history
            
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            logger.error(error_msg)
            history.append((message, f"❌ {error_msg}"))
            return "", history
    
    async def _chat_async(self, message: str, messages: List[dict], model: str) -> str:
        """Async chat implementation"""
        await self._initialize_bridge(model)
        return await self.bridge.chat(message, messages)
    
    def get_available_tools(self, model: str) -> str:
        """Get list of available tools"""
        loop = self._get_event_loop()
        
        try:
            loop.run_until_complete(self._initialize_bridge(model))
            
            tools = self.bridge.list_available_tools()
            
            if not tools:
                return "No tools available"
            
            tool_list = ["📋 **Available Tools:**", ""]
            for tool_name in tools:
                description = self.bridge.get_tool_description(tool_name)
                tool_list.append(f"• **{tool_name}**: {description}")
            
            return "\n".join(tool_list)
            
        except Exception as e:
            return f"Error loading tools: {str(e)}"
    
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
            available_models = [m["name"] for m in models_list.get("models", [])]
            
            # Filter for function-calling capable models
            recommended_models = [
                m for m in available_models 
                if any(x in m.lower() for x in ["llama3", "llama3.1", "llama3.2", "qwen", "mistral", "command"])
            ]
            
            if not recommended_models:
                recommended_models = available_models[:5]  # Take first 5 if no recommended
            
            default_model = "llama3.1:8b" if "llama3.1:8b" in recommended_models else recommended_models[0]
            
        except Exception as e:
            logger.warning(f"Could not fetch Ollama models: {e}")
            recommended_models = ["llama3.1:8b", "llama3.2:3b", "qwen2.5:7b"]
            default_model = "llama3.1:8b"
        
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
                        bubble_full_width=False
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
                fn=lambda: ([], ""),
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
