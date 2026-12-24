# Redactions

Personal identifiers were removed or replaced. Secret values are omitted from this list.

## Folder rename

- The numeric account directory was renamed to `ACCOUNT` in every zip path.

## System text

### `s.1.0.cod26.txt`

- `VoiceOutputDevice`
- `SoundInputDevice`
- `SoundOutputDevice`
- `Monitor`
- `RefreshRate`
- `Resolution`
- `WindowHeight`
- `WindowWidth`
- `WindowX`
- `WindowY`
- `GPUName`
- `DisplayDriverVersion`
- `DisplayDriverVersionRecommended`
- `DetectedFrequencyGHz`
- `DetectedMemoryAmountMB`
- `GPUDriverVersion`
- `LastSavedDriveType`
- `LastUsedGPU`

### `s.1.0.cod25.txt0`

- `VoiceOutputDevice`
- `SoundInputDevice`
- `SoundOutputDevice`
- `Monitor`
- `RefreshRate`
- `Resolution`
- `WindowHeight`
- `WindowWidth`
- `WindowX`
- `WindowY`
- `GPUName`
- `DisplayDriverVersion`
- `DisplayDriverVersionRecommended`
- `DetectedFrequencyGHz`
- `DetectedMemoryAmountMB`
- `GPUDriverVersion`
- `LastSavedDriveType`
- `LastUsedGPU`

### `s.1.0.cod25.txt1`

- `VoiceOutputDevice`
- `SoundInputDevice`
- `SoundOutputDevice`
- `Monitor`
- `RefreshRate`
- `Resolution`
- `WindowHeight`
- `WindowWidth`
- `WindowX`
- `WindowY`
- `GPUName`
- `DisplayDriverVersion`
- `DisplayDriverVersionRecommended`
- `DetectedFrequencyGHz`
- `DetectedMemoryAmountMB`
- `GPUDriverVersion`
- `LastSavedDriveType`
- `LastUsedGPU`

## Local text

### `ACCOUNT/g.cod26.1.0.l.txt`

- `TargetRefreshRate@0`
- `TargetRefreshRate@1`

### `ACCOUNT/g.cod25.1.0.l.txt0`

- `TargetRefreshRate@0`

### `ACCOUNT/g.cod25.1.0.l.txt1`

- `TargetRefreshRate@0`

`VoiceInputDevice` was left unchanged because the stored value is a generic placeholder.

## COD25 binaries

COD25 profile binaries, CDB stores, keybind headers, and slot markers were kept. After the folder rename they were re-scanned for the account ID, GUID patterns, and the distinctive monitor, GPU, driver, and audio-device strings. No COD25 member was omitted.
