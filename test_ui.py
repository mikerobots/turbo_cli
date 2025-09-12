#!/usr/bin/env python3
"""
Test file for Terminal UI
Demonstrates all UI features including menus, alerts, and streaming text
"""

import time
import threading
from terminal_ui import TerminalUI, Colors, MenuItem


class UIDemo:
    """Demo application for testing the Terminal UI"""
    
    def __init__(self):
        self.ui = TerminalUI()
        self.setup_callbacks()
        
    def setup_callbacks(self):
        """Set up UI callbacks"""
        self.ui.on_submit = self.handle_submit
        self.ui.on_slash_command = self.handle_slash_command
        self.ui.on_escape = self.handle_escape
        self.ui.on_menu_select = self.handle_menu_select
        
        # Set initial status text
        self.ui.set_status("Type a message and press Enter • Press '/' for commands • ESC for options")
        
    def handle_submit(self, text: str):
        """Handle text submission"""
        self.ui.add_message(f"You: {text}", Colors.INPUT)
        
        # Update status to show AI is thinking
        self.ui.set_status("AI is thinking...")
        
        # Simulate AI response in a separate thread
        threading.Thread(target=self.simulate_ai_response, args=(text,), daemon=True).start()
        
    def handle_slash_command(self):
        """Handle slash command menu"""
        self.ui.show_menu("Commands", [
            "/help - Show help",
            "/clear - Clear screen", 
            "/settings - Settings menu",
            "/colors - Test colors",
            "/stream - Test streaming",
            "/exit - Exit application"
        ])
        
    def handle_escape(self):
        """Handle escape key"""
        self.ui.show_alert("Options", "Press '/' for commands\nPress Ctrl-C to exit\nPress Enter to dismiss")
        
    def handle_menu_select(self, items: list[MenuItem]):
        """Handle menu selection"""
        if not items:
            return
            
        selected = items[0].value
        
        if "/help" in selected:
            self.show_help()
        elif "/clear" in selected:
            self.clear_screen()
        elif "/settings" in selected:
            self.show_settings_menu()
        elif "/colors" in selected:
            self.test_colors()
        elif "/stream" in selected:
            self.test_streaming()
        elif "/exit" in selected:
            self.ui.stop()
            
    def show_help(self):
        """Show help information"""
        help_text = """
Terminal UI Help
================

Key Bindings:
• Enter - Send message
• Up/Down - Navigate history
• Ctrl-A - Move to beginning of line
• Ctrl-E - Move to end of line
• Ctrl-K - Delete to end of line
• Ctrl-U - Clear line
• Ctrl-W - Delete word backward
• Alt-B - Move word backward  
• Alt-F - Move word forward
• Page Up/Down - Scroll text
• ESC - Show options
• / - Show commands (when input is empty)

Features:
• Multi-line input with word wrapping
• Command history
• Color support
• Selection menus
• Alert dialogs
• Streaming text display
"""
        self.ui.add_message(help_text, Colors.SUCCESS)
        
    def clear_screen(self):
        """Clear the text buffer"""
        self.ui.text_buffer.lines.clear()
        self.ui.text_buffer.scroll_offset = 0
        self.ui.add_message("Screen cleared", Colors.WARNING)
        
    def show_settings_menu(self):
        """Show settings menu with multiple selection"""
        menu = self.ui.show_menu("Settings", [
            "Enable notifications",
            "Show timestamps",
            "Auto-scroll",
            "Dark mode",
            "Sound effects"
        ], allow_multiple=True)
        
        # Pre-select some items for demo
        menu.items[0].selected = True
        menu.items[2].selected = True
        
    def test_colors(self):
        """Test all available colors"""
        self.ui.add_message("Testing color themes:", Colors.HEADER)
        self.ui.add_message("Default color", Colors.DEFAULT)
        self.ui.add_message("Input color", Colors.INPUT)
        self.ui.add_message("Header color", Colors.HEADER)
        self.ui.add_message("Error color", Colors.ERROR)
        self.ui.add_message("Success color", Colors.SUCCESS)
        self.ui.add_message("Warning color", Colors.WARNING)
        
    def test_streaming(self):
        """Test streaming text display"""
        threading.Thread(target=self._stream_demo, daemon=True).start()
        
    def _stream_demo(self):
        """Streaming demo worker"""
        self.ui.add_message("Starting streaming demo...", Colors.WARNING)
        time.sleep(0.5)
        
        text = """This is a demonstration of streaming text. 
The text appears word by word to simulate an AI generating responses. 
This creates a more dynamic and engaging user experience. 
The UI automatically handles line wrapping and scrolling as new content arrives."""
        
        words = text.split()
        current_line = ""
        
        for i, word in enumerate(words):
            current_line += word + " "
            
            # Break into lines periodically
            if len(current_line) > 60 or i == len(words) - 1:
                self.ui.add_message(current_line.strip(), Colors.WARNING)
                current_line = ""
                time.sleep(0.15)
                
    def simulate_ai_response(self, user_text: str):
        """Simulate an AI response with streaming"""
        time.sleep(0.3)
        
        # Update status to streaming
        self.ui.set_status("AI is generating response...")
        
        # Start response
        self.ui.add_message("AI: Thinking...", Colors.SUCCESS)
        time.sleep(0.5)
        
        # Generate response based on input
        if "hello" in user_text.lower():
            response = "Hello! I'm a simulated AI assistant demonstrating the terminal UI capabilities. Try pressing '/' for commands or ESC for options."
        elif "test" in user_text.lower():
            response = "Running test sequence... The UI supports multi-line input, command history, selection menus, and real-time streaming. All Unix key bindings like Ctrl-A, Ctrl-E, and Ctrl-K are supported."
        elif "status" in user_text.lower():
            response = "Notice the status text below the input box! It shows the current state of the application. It's displayed in bold light purple and updates dynamically."
        elif "?" in user_text:
            response = "I see you have a question! This demo shows how the UI handles various types of interactions. Try typing '/help' for more information about available features."
        else:
            response = f"I received your message: '{user_text}'. This UI supports streaming responses, color themes, and interactive menus. Press '/' to explore available commands."
            
        # Stream the response
        words = response.split()
        current_line = ""
        
        for i, word in enumerate(words):
            current_line += word + " "
            
            if len(current_line) > 70 or i == len(words) - 1:
                self.ui.add_message(current_line.strip(), Colors.SUCCESS)
                current_line = ""
                time.sleep(0.1)
        
        # Reset status when done
        self.ui.set_status("Ready • Type a message and press Enter • '/' for commands")
                
    def run(self):
        """Run the demo application"""
        # Welcome message
        self.ui.add_message("╔══════════════════════════════════════╗", Colors.HEADER)
        self.ui.add_message("║  Terminal UI Demo Application        ║", Colors.HEADER)
        self.ui.add_message("╚══════════════════════════════════════╝", Colors.HEADER)
        self.ui.add_message("", Colors.DEFAULT)
        self.ui.add_message("Welcome! This is a demonstration of the Terminal UI.", Colors.SUCCESS)
        self.ui.add_message("• Type a message and press Enter to send", Colors.DEFAULT)
        self.ui.add_message("• Press '/' for commands menu", Colors.DEFAULT)
        self.ui.add_message("• Press ESC for options", Colors.DEFAULT)
        self.ui.add_message("• Use arrow keys to navigate history", Colors.DEFAULT)
        self.ui.add_message("• Press Ctrl-C to exit", Colors.DEFAULT)
        self.ui.add_message("─" * 40, Colors.HEADER)
        
        try:
            # Run the UI main loop
            self.ui.run()
        except KeyboardInterrupt:
            print("\nExiting...")


def main():
    """Main entry point"""
    demo = UIDemo()
    demo.run()


if __name__ == "__main__":
    main()