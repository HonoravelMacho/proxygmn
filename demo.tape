# VHS Tape for proxygmn Demo GIF
# Run with: vhs demo.tape

Output demo.gif

Set FontSize 15
Set Width 1200
Set Height 750
Set Theme "Dracula"
Set Padding 20
Set TypingSpeed 120ms

Hide
Type "python3 -m proxygmn.cli"
Enter
Sleep 1s
Show

# Pause on main menu
Sleep 1.5s

# Press 2 to view keys and test status
Type "2"
Enter
Sleep 2.5s

# Type 'y' to confirm key testing
Type "y"
Enter
Sleep 5s

# Return to menu
Enter
Sleep 1s

# Exit
Type "0"
Enter
Sleep 1s
