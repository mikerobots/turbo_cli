#!/usr/bin/env python3
"""
AI Chat Application
Main application class that can be extended with actual AI integration
"""

import threading
import queue
import time
from typing import Optional, Callable, Dict, Any
from abc import ABC, abstractmethod
from terminal_ui import TerminalUI, Colors, MenuItem


class AIProvider(ABC):
    """Abstract base class for AI providers"""
    
    @abstractmethod
    def generate_response(self, prompt: str, stream_callback: Callable[[str], None]) -> str:
        """
        Generate AI response
        Args:
            prompt: User input prompt
            stream_callback: Callback to stream partial responses
        Returns:
            Complete response text
        """
        pass
    
    @abstractmethod
    def cancel_generation(self):
        """Cancel ongoing generation"""
        pass


class MockAIProvider(AIProvider):
    """Mock AI provider for testing"""
    
    def __init__(self):
        self.cancelled = False
        
    def generate_response(self, prompt: str, stream_callback: Callable[[str], None]) -> str:
        """Generate mock response with streaming"""
        self.cancelled = False
        
        # Simulate thinking
        time.sleep(0.5)
        
        # Generate response based on input
        if "hello" in prompt.lower():
            response = "Hello! How can I assist you today?"
        elif "help" in prompt.lower():
            response = "I'm here to help! You can ask me questions, request assistance with tasks, or just have a conversation."
        else:
            response = f"I understand you said: '{prompt}'. How can I help you with that?"
            
        # Stream response word by word
        words = response.split()
        streamed = ""
        
        for word in words:
            if self.cancelled:
                break
            streamed += word + " "
            stream_callback(word + " ")
            time.sleep(0.05)
            
        return streamed.strip()
        
    def cancel_generation(self):
        """Cancel generation"""
        self.cancelled = True


class AIChatApplication:
    """Main AI Chat Application"""
    
    def __init__(self, ai_provider: Optional[AIProvider] = None):
        self.ui = TerminalUI()
        self.ai_provider = ai_provider or MockAIProvider()
        self.response_queue = queue.Queue()
        self.current_generation_thread: Optional[threading.Thread] = None
        self.settings = self._load_default_settings()
        
        self._setup_callbacks()
        
    def _load_default_settings(self) -> Dict[str, Any]:
        """Load default application settings"""
        return {
            "auto_scroll": True,
            "show_timestamps": False,
            "enable_notifications": False,
            "dark_mode": True,
            "sound_effects": False,
            "stream_responses": True,
            "max_history": 100,
        }
        
    def _setup_callbacks(self):
        """Set up UI callbacks"""
        self.ui.on_submit = self.handle_user_input
        self.ui.on_slash_command = self.show_command_menu
        self.ui.on_escape = self.show_escape_menu
        self.ui.on_menu_select = self.handle_menu_selection
        
        # Set initial status
        self.ui.set_status("Ready • Type your message and press Enter • '/' for commands")
        
    def handle_user_input(self, text: str):
        """Handle user input submission"""
        # Display user message
        if self.settings["show_timestamps"]:
            timestamp = time.strftime("%H:%M:%S")
            self.ui.add_message(f"[{timestamp}] You: {text}", Colors.INPUT)
        else:
            self.ui.add_message(f"You: {text}", Colors.INPUT)
            
        # Update status
        self.ui.set_status("AI is thinking...")
            
        # Cancel any ongoing generation
        if self.current_generation_thread and self.current_generation_thread.is_alive():
            self.ai_provider.cancel_generation()
            self.current_generation_thread.join(timeout=1)
            
        # Start new generation in background
        self.current_generation_thread = threading.Thread(
            target=self._generate_response,
            args=(text,),
            daemon=True
        )
        self.current_generation_thread.start()
        
    def _generate_response(self, prompt: str):
        """Generate AI response in background"""
        try:
            # Update status
            self.ui.set_status("AI is generating response...")
            
            # Show thinking indicator
            self.ui.add_message("AI: ", Colors.SUCCESS)
            
            if self.settings["stream_responses"]:
                # Stream response
                def stream_callback(token: str):
                    self.ui.add_message(token, Colors.SUCCESS)
                    
                response = self.ai_provider.generate_response(prompt, stream_callback)
            else:
                # Non-streaming response
                response = self.ai_provider.generate_response(prompt, lambda x: None)
                self.ui.add_message(response, Colors.SUCCESS)
            
            # Reset status when done
            self.ui.set_status("Ready • Type your message and press Enter • '/' for commands")
                
        except Exception as e:
            self.ui.add_message(f"Error: {str(e)}", Colors.ERROR)
            self.ui.set_status("Error occurred • Ready for new message")
            
    def show_command_menu(self):
        """Show command menu"""
        commands = [
            "/new - Start new conversation",
            "/save - Save conversation",
            "/load - Load conversation",
            "/settings - Open settings",
            "/clear - Clear screen",
            "/help - Show help",
            "/about - About this application",
            "/exit - Exit application"
        ]
        self.ui.show_menu("Commands", commands)
        
    def show_escape_menu(self):
        """Show escape menu options"""
        options = [
            "Cancel current generation",
            "Clear input",
            "Show shortcuts",
            "Settings",
            "Continue"
        ]
        self.ui.show_menu("Options", options)
        
    def handle_menu_selection(self, items: list[MenuItem]):
        """Handle menu item selection"""
        if not items:
            return
            
        selected = items[0].value
        
        # Command menu handlers
        if "/new" in selected:
            self.new_conversation()
        elif "/save" in selected:
            self.save_conversation()
        elif "/load" in selected:
            self.load_conversation()
        elif "/settings" in selected:
            self.show_settings()
        elif "/clear" in selected:
            self.clear_screen()
        elif "/help" in selected:
            self.show_help()
        elif "/about" in selected:
            self.show_about()
        elif "/exit" in selected:
            self.exit_application()
            
        # Escape menu handlers
        elif "Cancel current" in selected:
            self.cancel_generation()
        elif "Clear input" in selected:
            self.ui.input_box.clear()
        elif "Show shortcuts" in selected:
            self.show_shortcuts()
        elif "Settings" in selected:
            self.show_settings()
            
    def new_conversation(self):
        """Start a new conversation"""
        self.clear_screen()
        self.ui.add_message("New conversation started", Colors.SUCCESS)
        self.ui.add_message("─" * 40, Colors.HEADER)
        
    def save_conversation(self):
        """Save current conversation"""
        # TODO: Implement actual save functionality
        self.ui.show_alert("Save", "Conversation saved to 'chat_history.txt'")
        
    def load_conversation(self):
        """Load a saved conversation"""
        # TODO: Implement actual load functionality
        self.ui.show_alert("Load", "Loading conversation from 'chat_history.txt'")
        
    def show_settings(self):
        """Show settings menu"""
        settings_items = []
        for key, value in self.settings.items():
            label = key.replace("_", " ").title()
            if value:
                label = f"✓ {label}"
            else:
                label = f"  {label}"
            settings_items.append(label)
            
        menu = self.ui.show_menu("Settings", settings_items, allow_multiple=True)
        
        # Set current selections
        for i, (key, value) in enumerate(self.settings.items()):
            menu.items[i].selected = value
            
    def clear_screen(self):
        """Clear the screen"""
        self.ui.text_buffer.lines.clear()
        self.ui.text_buffer.scroll_offset = 0
        
    def show_help(self):
        """Show help information"""
        help_text = """
AI Chat Application Help
========================

Commands:
• /new      - Start new conversation
• /save     - Save conversation
• /load     - Load conversation  
• /settings - Open settings
• /clear    - Clear screen
• /help     - Show this help
• /exit     - Exit application

Keyboard Shortcuts:
• Enter     - Send message
• Up/Down   - Navigate history
• Ctrl-A    - Move to beginning
• Ctrl-E    - Move to end
• Ctrl-K    - Delete to end
• Ctrl-U    - Clear line
• Ctrl-W    - Delete word
• Alt-B/F   - Move word back/forward
• Page Up/Down - Scroll conversation
• ESC       - Show options
• /         - Show commands

Tips:
• Messages support multi-line input
• The input box expands automatically
• Command history is preserved
• Use Page Up/Down to review conversation
"""
        self.ui.add_message(help_text, Colors.SUCCESS)
        
    def show_about(self):
        """Show about information"""
        about_text = """
AI Chat Terminal Application
Version 1.0.0

A modern terminal-based AI chat interface with:
• Full Unix key binding support
• Streaming responses
• Color themes
• Interactive menus
• Command history
• Multi-line input

Built with Python and Curses
"""
        self.ui.add_message(about_text, Colors.HEADER)
        
    def show_shortcuts(self):
        """Show keyboard shortcuts"""
        shortcuts = """
Keyboard Shortcuts:
━━━━━━━━━━━━━━━━━
Navigation:
  ↑/↓     Previous/Next in history
  ←/→     Move cursor left/right
  Home    Beginning of line
  End     End of line
  
Editing:
  Ctrl-A  Beginning of line
  Ctrl-E  End of line
  Ctrl-K  Delete to end
  Ctrl-U  Clear line
  Ctrl-W  Delete word backward
  Alt-B   Word backward
  Alt-F   Word forward
  
Other:
  Enter   Send message
  ESC     Options menu
  /       Commands (when empty)
  PgUp/Dn Scroll conversation
"""
        self.ui.add_message(shortcuts, Colors.WARNING)
        
    def cancel_generation(self):
        """Cancel ongoing AI generation"""
        if self.current_generation_thread and self.current_generation_thread.is_alive():
            self.ai_provider.cancel_generation()
            self.ui.add_message("\n[Generation cancelled]", Colors.WARNING)
            
    def exit_application(self):
        """Exit the application"""
        self.ui.show_alert("Exit", "Thank you for using AI Chat!\nPress Enter to exit.")
        self.ui.stop()
        
    def run(self):
        """Run the application"""
        # Show welcome message
        self.show_welcome()
        
        try:
            # Run UI main loop
            self.ui.run()
        except KeyboardInterrupt:
            pass
        finally:
            # Cleanup
            if self.current_generation_thread:
                self.ai_provider.cancel_generation()
                
    def show_welcome(self):
        """Show welcome message"""
        welcome = """
╔════════════════════════════════════════╗
║     AI Chat Terminal Application       ║
╚════════════════════════════════════════╝

Welcome! Start chatting with AI.
• Type your message and press Enter
• Press '/' for commands
• Press ESC for options
• Press Ctrl-C to exit
"""
        self.ui.add_message(welcome, Colors.HEADER)
        self.ui.add_message("─" * 40, Colors.HEADER)


def main():
    """Main entry point"""
    app = AIChatApplication()
    app.run()


if __name__ == "__main__":
    main()