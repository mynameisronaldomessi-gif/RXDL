REXO MEDIA V2 - Windows portable build

This project is configured to produce a Windows EXE using GitHub Actions.
The current ChatGPT build environment is Linux, so a Windows EXE cannot be compiled here.

To obtain the EXE:
1. Create a GitHub repository and upload the contents of this folder.
2. Open the repository's Actions tab.
3. Run 'Build REXO MEDIA for Windows' using Run workflow.
4. Download the 'RexoMedia-Windows-Portable' artifact.
5. Extract it and double-click RexoMedia.exe.

The workflow downloads a Windows FFmpeg build and bundles ffmpeg.exe into the one-file app.
Review FFmpeg's license/notice requirements for the build before distributing the app.
