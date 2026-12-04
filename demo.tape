# VHS Tape for proxygmn Demo GIF
# Run with: vhs demo.tape

Output demo.gif

Set FontSize 15
Set Width 1200
Set Height 750
Set Theme "Dracula"
Set Padding 20

Hide
Type "python3 -m proxygmn.cli"
Enter
Sleep 1s
Show

# Press 2 to view keys and metrics dashboard
Type "2"
Enter
Sleep 2s

# Type 'y' to test connection of all keys
Type "y"
Enter
Sleep 4s

# Press Enter to go back to main menu
Enter
Sleep 1s

# Press 0 to exit
Type "0"
Enter
Sleep 1s
