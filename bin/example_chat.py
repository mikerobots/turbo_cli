#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

"""
Example Chat Application using the new UI API

This demonstrates how to use the modular UI system with the clean API.
"""

import time
import threading
from typing import Optional, Dict, Any, List
from libs.ui import UIController, UIConfig, UIEventHandler, MessageType, StatusType


class MockAI:
    """Mock AI for demonstration"""
    
    def generate(self, prompt: str, stream_callback=None):
        """Generate a mock response"""
        responses = {
            "hello": "Hello! I'm your AI assistant. How can I help you today?",
            "help": "I can assist with various tasks. Try asking me questions or giving me commands!",
            "status": "The status indicator below the input shows the current state of the application.",
            "test": "This is a test response demonstrating the UI capabilities."
        }
        
        # Find matching response
        prompt_lower = prompt.lower()
        for key, response in responses.items():
            if key in prompt_lower:
                if stream_callback:
                    # Stream the response
                    words = response.split()
                    for word in words:
                        stream_callback(word + " ")
                        time.sleep(0.05)
                return response
                
        # Default response
        default = f"I understood: '{prompt}'. The UI is working perfectly!"
        if stream_callback:
            words = default.split()
            for word in words:
                stream_callback(word + " ")
                time.sleep(0.05)
        return default


class ChatApplication(UIEventHandler):
    """
    Example chat application using the UI API
    """
    
    def __init__(self):
        """Initialize the chat application"""
        # Configure the UI
        self.config = UIConfig(
            title="AI Chat Assistant",
            show_timestamps=False,
            show_status=True,
            status_messages={
                StatusType.IDLE: "Ready • Type your message • '/' for commands • ESC for options",
                StatusType.THINKING: "AI is thinking...",
                StatusType.GENERATING: "AI is generating response...",
                StatusType.ERROR: "Error occurred • Ready for new message"
            },
            color_scheme={
                'user': 'cyan',
                'assistant': 'green',
                'system': 'yellow',
                'error': 'red',
                'status': 147,  # Periwinkle
                'input_border': 'white'
            }
        )
        
        # Create UI controller with this as the event handler
        self.ui = UIController(self.config, self)
        
        # Mock AI for demonstration
        self.ai = MockAI()
        
        # Track conversation
        self.conversation_count = 0
        
    def on_user_input(self, text: str, metadata: Optional[Dict[str, Any]] = None):
        """Handle user input"""
        self.conversation_count += 1
        
        # Display user message
        self.ui.display_user_message(text)
        
        # Process in background thread
        threading.Thread(
            target=self._process_ai_response,
            args=(text,),
            daemon=True
        ).start()
        
    def _process_ai_response(self, user_input: str):
        """Process AI response in background"""
        # Show thinking indicator
        self.ui.show_thinking_indicator()
        time.sleep(0.5)
        
        # Switch to generating
        self.ui.show_generating_indicator()
        
        # Start AI message
        self.ui.display_message("AI: ", MessageType.ASSISTANT)
        
        # Stream response
        def stream_callback(token: str):
            self.ui.stream_assistant_message(token)
            
        response = self.ai.generate(user_input, stream_callback)
        
        # Clear status
        self.ui.clear_status()
        
    def on_command(self, command: str, args: List[str]):
        """Handle slash commands"""
        commands = {
            'help': self.show_help,
            'clear': self.clear_screen,
            'stats': self.show_stats,
            'theme': self.change_theme,
            'exit': self.exit_app,
            'about': self.show_about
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
        self.ui.show_menu(
            "Options",
            [
                "Continue chatting",
                "Clear screen",
                "Show statistics",
                "Change theme",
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
            pass  # Just close menu
        elif "Clear" in selection:
            self.clear_screen([])
        elif "statistics" in selection:
            self.show_stats([])
        elif "theme" in selection:
            self.show_theme_menu()
        elif "Exit" in selection:
            self.exit_app([])
            
    def show_help(self, args: List[str]):
        """Show help information"""
        help_text = """
╔════════════════════════════════════════╗
║            HELP MENU                   ║
╚════════════════════════════════════════╝

Available Commands:
━━━━━━━━━━━━━━━━━
/help    - Show this help menu
/clear   - Clear the conversation
/stats   - Show conversation statistics
/theme   - Change color theme
/about   - About this application
/exit    - Exit the application

Keyboard Shortcuts:
━━━━━━━━━━━━━━━━━
Enter    - Send message
↑/↓      - Navigate history
Ctrl+A   - Beginning of line
Ctrl+E   - End of line
Ctrl+K   - Delete to end
Ctrl+U   - Clear line
ESC      - Show options menu
/        - Commands (when empty)

Tips:
• Messages support multi-line input
• The input box expands automatically
• Status shows current AI activity
• Page Up/Down scrolls conversation
"""
        self.ui.display_message(help_text, MessageType.INFO)
        
    def clear_screen(self, args: List[str]):
        """Clear the screen"""
        self.ui.clear_screen()
        self.ui.display_message("Conversation cleared", MessageType.SYSTEM)
        self.ui.display_message("─" * 40, MessageType.SYSTEM)
        
    def show_stats(self, args: List[str]):
        """Show statistics"""
        history = self.ui.get_message_history()
        user_messages = len([m for m in history if m['type'] == MessageType.USER])
        ai_messages = len([m for m in history if m['type'] == MessageType.ASSISTANT])
        
        stats = f"""
📊 Conversation Statistics
━━━━━━━━━━━━━━━━━━━━━━━
Total exchanges: {self.conversation_count}
User messages: {user_messages}
AI responses: {ai_messages}
Total messages: {len(history)}
━━━━━━━━━━━━━━━━━━━━━━━
"""
        self.ui.display_message(stats, MessageType.INFO)
        
    def change_theme(self, args: List[str]):
        """Change color theme"""
        if args and args[0] in ['dark', 'light', 'high-contrast']:
            theme = args[0]
            self.ui.display_message(f"Theme changed to: {theme}", MessageType.SUCCESS)
        else:
            self.show_theme_menu()
            
    def show_theme_menu(self):
        """Show theme selection menu"""
        self.ui.show_menu(
            "Select Theme",
            ["Default", "Dark", "Light", "High Contrast"],
            allow_multiple=False
        )
        
    def show_about(self, args: List[str]):
        """Show about information"""
        about_text = """
╔════════════════════════════════════════╗
║     AI Chat Terminal Application       ║
║           Version 2.0                  ║
╚════════════════════════════════════════╝

Built with the modular Terminal UI system
featuring:
• Clean API abstraction
• Extensible configuration
• Real-time status updates
• Thread-safe operation
• Full Unix key bindings

© 2024 - Example Application
"""
        self.ui.display_message(about_text, MessageType.INFO)
        
    def exit_app(self, args: List[str]):
        """Exit the application"""
        self.ui.display_message("Thank you for using AI Chat!", MessageType.SUCCESS)
        self.ui.display_message("Goodbye! 👋", MessageType.SUCCESS)
        time.sleep(1)
        self.ui.stop()
        
    def run(self):
        """Run the application"""
        # Start the UI
        self.ui.start()
        
        # Show welcome message
        self.show_welcome()
        
        # Wait for UI to finish
        self.ui.wait()
        
    def show_welcome(self):
        """Show welcome message"""
        welcome = """
╔════════════════════════════════════════╗
║     Welcome to AI Chat Assistant      ║
║         Powered by Terminal UI         ║
╚════════════════════════════════════════╝

Type a message and press Enter to chat!
Type '/' for commands or press ESC for options.

Try: "hello", "help", "status", or any question!
"""
        self.ui.display_message(welcome, MessageType.SUCCESS)
        self.ui.display_message("─" * 40, MessageType.SYSTEM)


def main():
    """Main entry point"""
    try:
        app = ChatApplication()
        app.run()
    except KeyboardInterrupt:
        print("\nExiting...")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()