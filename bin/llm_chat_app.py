#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

"""
LLM Chat Application with llama.cpp Server Integration

This application demonstrates the integration of the LLM client with the UI system
for real-time chat with a llama.cpp server.
"""

import time
import threading
from typing import Optional, Dict, Any, List
from libs.ui import UIController, UIConfig, UIEventHandler, MessageType, StatusType
from base import Config, get_logger, LogCategory
from libs.llm_stream import connect_with_config, Message


class LLMChatApplication(UIEventHandler):
    """
    Chat application with LLM server integration
    """
    
    def __init__(self):
        """Initialize the chat application"""
        # Load configuration
        self.config = Config()
        self.logger = get_logger()
        
        # Configure the UI
        ui_config = UIConfig(
            title="LLM Chat (llama.cpp)",
            show_timestamps=self.config.get("ui.show_timestamps", False),
            show_status=True,
            status_messages={
                StatusType.IDLE: "Ready • Type your message • '/' for commands",
                StatusType.THINKING: "LLM is processing...",
                StatusType.GENERATING: "LLM is generating response...",
                StatusType.ERROR: "Connection error • Check server status"
            }
        )
        
        # Create UI controller
        self.ui = UIController(ui_config, self)
        
        # Initialize LLM client
        self.llm_client = connect_with_config()
        
        # Conversation history
        self.conversation_history: List[Message] = []
        self.system_prompt = self.config.get("messaging.system_prompt", 
                                            "You are a helpful assistant.")
        
        # Thread management
        self.current_generation_thread: Optional[threading.Thread] = None
        self.stop_generation = threading.Event()
        
        # Statistics
        self.total_messages = 0
        self.total_tokens = 0
        self.session_start = time.time()
        
    def on_user_input(self, text: str, metadata: Optional[Dict[str, Any]] = None):
        """Handle user input"""
        self.total_messages += 1
        
        # Log the interaction
        self.logger.log_message("user", text)
        
        # Display user message
        self.ui.display_user_message(text)
        
        # Add to conversation history
        user_message = Message("user", text)
        self.conversation_history.append(user_message)
        
        # Cancel any ongoing generation
        if self.current_generation_thread and self.current_generation_thread.is_alive():
            self.stop_generation.set()
            self.llm_client.stop_streaming()
            self.current_generation_thread.join(timeout=1)
        
        # Start new generation in background
        self.stop_generation.clear()
        self.current_generation_thread = threading.Thread(
            target=self._generate_response,
            args=(text,),
            daemon=True
        )
        self.current_generation_thread.start()
        
    def _generate_response(self, user_input: str):
        """Generate LLM response in background"""
        try:
            # Test connection first
            if not self.llm_client.test_connection():
                self.ui.display_message(
                    "⚠️ Cannot connect to LLM server. Please check if llama.cpp server is running.",
                    MessageType.ERROR
                )
                self.ui.update_status(StatusType.ERROR)
                self.logger.log_error(
                    Exception("LLM server connection failed"),
                    context="connection_test"
                )
                return
            
            # Show thinking indicator
            self.ui.show_thinking_indicator()
            self.logger.log_ai_request(user_input, model=self.llm_client.config.model)
            
            # Prepare messages for chat
            messages = []
            if self.system_prompt:
                messages.append(Message("system", self.system_prompt))
            
            # Add conversation history (limited to prevent context overflow)
            max_history = self.config.get("messaging.max_conversation_length", 20)
            if len(self.conversation_history) > max_history:
                # Keep system prompt and recent messages
                messages.extend(self.conversation_history[-max_history:])
            else:
                messages.extend(self.conversation_history)
            
            # Switch to generating status
            self.ui.show_generating_indicator()
            
            # Start assistant message
            self.ui.display_message("Assistant: ", MessageType.ASSISTANT)
            
            # Stream response
            full_response = []
            
            def stream_callback(token: str):
                """Handle streaming tokens"""
                if not self.stop_generation.is_set():
                    full_response.append(token)
                    self.ui.stream_assistant_message(token)
            
            # Generate response
            response = self.llm_client.chat(
                messages,
                stream_callback=stream_callback,
                temperature=self.config.get("llm_server.temperature", 0.7),
                max_tokens=self.config.get("llm_server.max_tokens", 2048)
            )
            
            # Add assistant response to history
            assistant_message = Message("assistant", "".join(full_response))
            self.conversation_history.append(assistant_message)
            
            # Log the response
            self.logger.log_ai_response("".join(full_response), 
                                       model=self.llm_client.config.model)
            
            # Clear status
            self.ui.clear_status()
            
        except Exception as e:
            self.logger.log_error(e, context="response_generation")
            self.ui.display_message(
                f"\n❌ Error: {str(e)}",
                MessageType.ERROR
            )
            self.ui.update_status(StatusType.ERROR)
            
    def on_command(self, command: str, args: List[str]):
        """Handle slash commands"""
        commands = {
            'help': self.show_help,
            'clear': self.clear_conversation,
            'reset': self.reset_conversation,
            'stats': self.show_statistics,
            'server': self.show_server_info,
            'config': self.show_config,
            'system': self.set_system_prompt,
            'save': self.save_conversation,
            'load': self.load_conversation,
            'exit': self.exit_app
        }
        
        if command in commands:
            commands[command](args)
        else:
            self.ui.display_message(
                f"Unknown command: /{command}. Type /help for available commands.",
                MessageType.ERROR
            )
            
    def on_cancel(self):
        """Handle ESC key"""
        # Stop current generation if running
        if self.current_generation_thread and self.current_generation_thread.is_alive():
            self.stop_generation.set()
            self.llm_client.stop_streaming()
            self.ui.display_message("\n[Generation cancelled]", MessageType.WARNING)
            self.ui.clear_status()
        else:
            # Show options menu
            self.ui.show_menu(
                "Options",
                [
                    "Continue chatting",
                    "Clear conversation",
                    "Show statistics", 
                    "Server info",
                    "Exit application"
                ],
                allow_multiple=False
            )
            
    def on_menu_select(self, selections: List[str]):
        """Handle menu selection"""
        if not selections:
            return
            
        selection = selections[0]
        
        if "Continue" in selection:
            pass
        elif "Clear conversation" in selection:
            self.clear_conversation([])
        elif "statistics" in selection:
            self.show_statistics([])
        elif "Server info" in selection:
            self.show_server_info([])
        elif "Exit" in selection:
            self.exit_app([])
            
    def show_help(self, args: List[str]):
        """Show help information"""
        help_text = """
╔════════════════════════════════════════╗
║         LLM CHAT COMMANDS              ║
╚════════════════════════════════════════╝

Chat Commands:
━━━━━━━━━━━━
/help      - Show this help menu
/clear     - Clear conversation history
/reset     - Reset to new conversation
/stats     - Show session statistics
/server    - Show server information
/config    - Show current configuration
/system    - Set system prompt
/save      - Save conversation
/load      - Load conversation
/exit      - Exit application

Keyboard Shortcuts:
━━━━━━━━━━━━━━━━━
Enter      - Send message
ESC        - Cancel generation/Options
↑/↓        - Navigate history
Ctrl+A/E   - Beginning/End of line
Ctrl+K/U   - Delete to end/Clear line
Page Up/Dn - Scroll conversation

Server Configuration:
━━━━━━━━━━━━━━━━━━━
Edit config.json to change:
- host: LLM server host
- port: LLM server port  
- model: Model to use
- temperature: Creativity (0-1)
- max_tokens: Response length
"""
        self.ui.display_message(help_text, MessageType.INFO)
        
    def clear_conversation(self, args: List[str]):
        """Clear conversation history"""
        self.conversation_history.clear()
        self.ui.clear_screen()
        self.ui.display_message("Conversation cleared. Starting fresh!", MessageType.SUCCESS)
        self.logger.log_system_event("Conversation cleared")
        
    def reset_conversation(self, args: List[str]):
        """Reset to new conversation"""
        self.conversation_history.clear()
        self.total_messages = 0
        self.ui.clear_screen()
        self.show_welcome()
        self.logger.log_system_event("Conversation reset")
        
    def show_statistics(self, args: List[str]):
        """Show session statistics"""
        session_time = time.time() - self.session_start
        minutes = int(session_time / 60)
        seconds = int(session_time % 60)
        
        stats = f"""
📊 Session Statistics
━━━━━━━━━━━━━━━━━━━
Messages sent: {self.total_messages}
Conversation length: {len(self.conversation_history)}
Session duration: {minutes}m {seconds}s
Server: {self.llm_client.config.host}:{self.llm_client.config.port}
Model: {self.llm_client.config.model}
━━━━━━━━━━━━━━━━━━━
"""
        self.ui.display_message(stats, MessageType.INFO)
        
    def show_server_info(self, args: List[str]):
        """Show LLM server information"""
        config = self.llm_client.config
        is_connected = self.llm_client.test_connection()
        status = "✅ Connected" if is_connected else "❌ Disconnected"
        
        info = f"""
🖥️ LLM Server Information
━━━━━━━━━━━━━━━━━━━━━━
Status: {status}
Host: {config.host}
Port: {config.port}
Model: {config.model}
Endpoint: {config.endpoint}
Stream: {'Enabled' if config.stream else 'Disabled'}
Temperature: {config.temperature}
Max Tokens: {config.max_tokens}
Top P: {config.top_p}
Top K: {config.top_k}
━━━━━━━━━━━━━━━━━━━━━━

To change settings, edit config.json
"""
        self.ui.display_message(info, MessageType.INFO)
        
    def show_config(self, args: List[str]):
        """Show current configuration"""
        llm_config = self.config.get_section("llm_server")
        
        config_text = "Current LLM Configuration:\n"
        config_text += "━" * 30 + "\n"
        for key, value in llm_config.items():
            config_text += f"{key}: {value}\n"
            
        self.ui.display_message(config_text, MessageType.INFO)
        
    def set_system_prompt(self, args: List[str]):
        """Set system prompt"""
        if args:
            self.system_prompt = " ".join(args)
            self.ui.display_message(
                f"System prompt updated: {self.system_prompt}",
                MessageType.SUCCESS
            )
            # Clear history to apply new system prompt
            self.conversation_history.clear()
        else:
            self.ui.display_message(
                f"Current system prompt: {self.system_prompt}\n"
                "Usage: /system <new prompt>",
                MessageType.INFO
            )
            
    def save_conversation(self, args: List[str]):
        """Save conversation to file"""
        filename = args[0] if args else f"conversation_{int(time.time())}.json"
        try:
            import json
            with open(filename, 'w') as f:
                conversation = {
                    'system_prompt': self.system_prompt,
                    'messages': [{'role': msg.role, 'content': msg.content} 
                                for msg in self.conversation_history]
                }
                json.dump(conversation, f, indent=2)
            self.ui.display_message(
                f"Conversation saved to {filename}",
                MessageType.SUCCESS
            )
        except Exception as e:
            self.ui.display_message(
                f"Failed to save: {e}",
                MessageType.ERROR
            )
            
    def load_conversation(self, args: List[str]):
        """Load conversation from file"""
        if not args:
            self.ui.display_message(
                "Usage: /load <filename>",
                MessageType.ERROR
            )
            return
            
        filename = args[0]
        try:
            import json
            with open(filename, 'r') as f:
                data = json.load(f)
                
            self.system_prompt = data.get('system_prompt', '')
            self.conversation_history = [
                Message(msg['role'], msg['content'])
                for msg in data.get('messages', [])
            ]
            
            self.ui.clear_screen()
            self.ui.display_message(
                f"Loaded conversation from {filename}",
                MessageType.SUCCESS
            )
            
            # Display loaded messages
            for msg in self.conversation_history:
                if msg.role == "user":
                    self.ui.display_user_message(msg.content)
                elif msg.role == "assistant":
                    self.ui.display_assistant_message(msg.content)
                    
        except Exception as e:
            self.ui.display_message(
                f"Failed to load: {e}",
                MessageType.ERROR
            )
            
    def exit_app(self, args: List[str]):
        """Exit the application"""
        # Stop any ongoing generation
        if self.current_generation_thread and self.current_generation_thread.is_alive():
            self.stop_generation.set()
            self.llm_client.stop_streaming()
            
        self.ui.display_message("Goodbye! 👋", MessageType.SUCCESS)
        self.logger.log_system_event("Application exit")
        time.sleep(1)
        self.ui.stop()
        
    def run(self):
        """Run the application"""
        try:
            # Start the UI
            self.ui.start()
            
            # Log startup
            self.logger.log_system_event("LLM Chat Application started")
            
            # Show welcome message
            self.show_welcome()
            
            # Test server connection
            self.test_server_connection()
            
            # Wait for UI to finish
            self.ui.wait()
            
        except KeyboardInterrupt:
            self.logger.log_system_event("Application interrupted")
        except Exception as e:
            self.logger.log_error(e, context="application_run")
        finally:
            # Cleanup
            self.llm_client.close()
            
    def show_welcome(self):
        """Show welcome message"""
        welcome = f"""
╔════════════════════════════════════════╗
║      LLM Chat with llama.cpp          ║
╚════════════════════════════════════════╝

Connected to: {self.llm_client.config.host}:{self.llm_client.config.port}
Model: {self.llm_client.config.model}

Type your message and press Enter to chat!
Type /help for commands or press ESC for options.
"""
        self.ui.display_message(welcome, MessageType.SUCCESS)
        self.ui.display_message("─" * 40, MessageType.SYSTEM)
        
    def test_server_connection(self):
        """Test initial server connection"""
        self.ui.display_message("Testing server connection...", MessageType.SYSTEM)
        
        if self.llm_client.test_connection():
            self.ui.display_message(
                "✅ Successfully connected to LLM server!",
                MessageType.SUCCESS
            )
        else:
            self.ui.display_message(
                "⚠️ Could not connect to LLM server. Please ensure llama.cpp server is running.",
                MessageType.WARNING
            )
            self.ui.display_message(
                f"Expected server at: {self.llm_client.config.host}:{self.llm_client.config.port}",
                MessageType.WARNING
            )


def main():
    """Main entry point"""
    try:
        # Check for dependencies
        try:
            import sseclient
        except ImportError:
            print("Missing dependency: sseclient-py")
            print("Please install: pip install sseclient-py")
            return
            
        app = LLMChatApplication()
        app.run()
        
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()