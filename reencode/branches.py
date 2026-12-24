"""Navigation hints only. Do not extend the writer, preset slots or verified menu links here."""
from collections import defaultdict
import re

from menu_paths import PAGES

# Insert after an existing in-game row. The tab and subpage always come from that row.
# Keep the source rid for older registry pages so the original navigation shortcuts work.
REGISTRY = (
    (2, 5, 105, "Controller • Handheld"),
    (7, 24, 142, "Motion Sensor • Advanced"),
    (25, 29, 142, "Motion Sensor • Flick Stick"),
    (30, 32, 154, "Intelligent Movement"),
    (33, 38, 168, "Movement Behaviors"),
    (39, 42, 192, "Combat Behaviors • Advanced"),
    (43, 45, 198, "Overlay Behaviors • Advanced"),
    (46, 64, 28, "Mouse • Advanced"),
    (65, 67, 44, "Intelligent Movement"),
    (68, 73, 61, "Movement Behaviors"),
    (74, 86, 80, "Combat Behaviors • Advanced"),
    (87, 89, 94, "Overlay Behaviors • Advanced"),
    (90, 90, 346, "Menu"),
    (91, 96, 342, "Telemetry"),
    (97, 98, 309, "Subtitles"),
    (99, 116, 314, "HUD • Color Customization"),
    (117, 127, 314, "HUD • High Contrast"),
    (128, 191, 328, "HUD • Widgets"),
    (192, 194, 328, "HUD • Gameplay"),
    (195, 199, 324, "HUD • Crosshairs"),
    (200, 212, 328, "HUD • Motion Reduction"),
    (213, 213, 328, "HUD • Multiplayer Callouts"),
    (214, 222, 328, "HUD • Warzone Callouts"),
    (223, 232, 328, "HUD • Match Updates"),
    (235, 235, 267, "Global • Hearing Compensation"),
    (236, 243, 267, "Hearing Compensation • Curve 1"),
    (244, 251, 267, "Hearing Compensation • Curve 2"),
    (253, 253, 263, "Camera • Accessibility"),
    (259, 263, 356, "Privacy"),
    (264, 265, 348, "Content Filters"),
    (267, 268, 368, "Notification Alerts"),
)
# Exact names rather than guessing from numeric IDs or neighboring records.
ADDITIONS = (
    (28, "Mouse • Advanced", "MouseAcceleration MouseFilter MouseMonitorDistanceCoeff MouseSmoothing FreeLook MouseFlyingVehicleInvertPitch MouseGroundVehicleInvertPitch MouseFlightHorizontalSensibility MouseFlightVerticalSensibility"),
    (28, "Mouse • Sensitivity Per Zoom", "ADSTimingSensitivity ADSLowZoomSensitivity ADS2xZoomSensitivity ADS4xZoomSensitivity ADS6xZoomSensitivity ADS8xZoomSensitivity ADSHighZoomSensitivity"),
    (32, "Keybinds", "ToggleKeybindVisibility"),
    (44, "Intelligent Movement", "AutoMantleKBM LedgeHangMantleBehaviorKBM MantleStanceQueueingKBM"),
    (61, "Movement Behaviors", "CutParachuteInputSharedKBMEnabled FreeLookParachuteInputSharedKBMEnabled OpenParachuteInputSharedKBMEnabled ParachuteAutoDeployBehaviorKBMPremium"),
    (65, "View", "PitchSpeed YawSpeed"),
    (71, "Vehicle Behaviors", "VehicleMouseSteerSensitivity"),
    (80, "Combat Behaviors • Advanced", "AltFirePullsTriggerKBM AutoTriggerHoldBreathEnabledKbm AutoLootAllKBM canAutoToggleGasMaskKBM FireAimInterpolationEnabledKBM ToggleADSInterruptionKeyboard HoldAutomaticFireKBM MountPullAwayEnabledKBM WeaponCycleDelay WeaponSwitchWrapAround"),
    (80, "Combat Behaviors • Auto Fire", "ADSAutoFireKBM AutoFireAtEnemyEquipmentKBM AutoFireAtEnemyVehiclesKBM AutoFireEnableSniperKBM AutoFireKBM AutoFireOnlyADSKBM"),
    (94, "Overlay Behaviors", "MapLocationSelectionCursorSpeedMouse ToggleQuickInventory ToggleQuickInventoryDynamic ToggleSquadMissionCursor BackpackDragAndDrop"),
    (95, "Input Device", "InGameInputMethod"),
    (103, "Inputs", "ControllerOrientation GpadCustomButtonsConfigBase GpadCustomButtonsConfigEnabled SoundControllerSpeakerEnabled"),
    (105, "Controller • Menu Navigation", "GamepadMenuScrollDelayFirst GamepadMenuScrollDelayRestAccel GamepadMenuScrollDelayRestEnd GamepadMenuScrollDelayRestStart"),
    (123, "Aiming • Custom Sensitivity", "ViewHorzCustomSensitivity ViewVertCustomSensitivity"),
    (129, "Aiming • Third Person", "ThirdPersonADSCorrectionLockOnGpad"),
    (140, "Aim Assist", "AimAssistFOVScale AimAssistType"),
    (142, "Motion Sensor • Advanced", "GyroBehaviorWeapon GyroBehaviorWeaponSensitivityADS GyroBehaviorWeaponSensitivityHip GyroTurretVehicleEnabled"),
    (154, "Intelligent Movement", "MantleStanceQueueingGpad"),
    (168, "Movement Behaviors", "DoubleTapJukeDelay JukeBehaviorSetting IsFollowJumpLeader LeanEnabled SlideDiveInvertHoldGamepad"),
    (192, "Combat Behaviors • Advanced", "AutoTriggerHoldBreathEnabledGpad AutoLootAllGpad canAutoToggleGasMaskGamepad HoldAutomaticFireGamepad MountPullAwayEnabledGamepad MountPullAwayDelayMovementTypeGamepad ToggleADSInterruptionGamepad ToggleUseInteractEnableGpad"),
    (192, "Combat Behaviors • Auto Fire", "ADSAutoFireGpad AutoFireGpad AutoFireAtEnemyEquipmentGpad AutoFireAtEnemyVehiclesGpad AutoFireEnableSniperGpad AutoFireOnlyADSGpad"),
    (198, "Overlay Behaviors", "DangerPingBehaviorGpad MapLocationSelectionCursorSpeed ToggleSquadMission"),
    (202, "Display", "Brightness TargetRefreshRate AspectRatio DisplayMode PreferredDisplayMode RefreshRate Resolution WindowHeight WindowMaximized WindowWidth WindowX WindowY AmdAntilag2 IntelXeLL"),
    (212, "Sustainability", "UserEcoLowBatteryModeUI UserEcoLowBatteryThresholdUI SustainabilityReduceQualityIdle"),
    (215, "High Dynamic Range (HDR)", "HDRGamma HDRMaxLum HDRMinLum HDRUseWindowsDisplayMapping"),
    (226, "Global Quality • Resolution & Upscaling", "RendererWorkerCount AbsoluteTargetResolution AMDSuperResolution2Quality FSRFrameInterpolation AMDContrastAdaptiveSharpeningStrength AMDFidelityFX AMDSuperResolutionQuality IntelXeFG IntelXEFGMulti XeSSQuality DLSSModeMP DLSSFrameGeneration DLSSModelUI DLSSFrameGenerationDynamicMulti DLSSFrameGenerationmulti DLSSFrameGenerationmultiType NVIDIAImageScalingMP NVIDIAImageScalingQualityMP NVIDIAImageScalingSharpnessMP SMAAFilmicAlphaStrength"),
    (239, "Details & Textures", "MarksEntsPlayerOnly ShowBrass DepthOfFieldQuality CorpseLimit CinematicEmissive CinematicQuality DofWeaponDisable DofWorldDisable GPUUploadHeaps SubdivisionLevel CorpsesCullingThreshold ModelQuality ShadingQuality STLodSkip TerrainQuality"),
    (244, "Shadow & Lighting", "DxrDenoiser DxrMode ReflectionProbeHalfResolution AmbientLightingQuality ReflectionProbeRelighting ShadowFilteringQuality StaticSunshadowClipmapResolution"),
    (249, "Environment", "WaterCausticsMode WaterWaveWetness"),
    (254, "Field of View", "TargetHorizontalFoVSp"),
    (263, "Camera", "EnableVelocityBasedBlur Camera_smooth_factor"),
    (267, "Global", "WindowsSonicEnable ImmerseSpatialAudio ImmersePersonalization ThxLssEnabled"),
    (274, "Volumes", "HitMarkersVolume TelescopeVolume VoiceInputVolume VoiceInputVolumeBoost VoiceOutputVolume VoiceOutputVolumeBoost"),
    (279, "Voice Chat", "AllowDeathVoiceChat AutoJoinPartyVoiceChat AutoJoinVoiceChatAtMatchStart PushToTalkEnabledOnMatchStart VoiceMuteStrategy"),
    (293, "Subtitles", "SubtitlesDMZ SubtitlesFTUEVideo SubtitleSpeakerDirection SubtitleSpeakerName SubtitlesUV SubtitlesFontSize_Handheld"),
    (302, "Functionality", "MuteLicensedMusic SndHitMarkerAlias"),
    (314, "Menu • Readability", "Language TextChatFontSizeIndex_Handheld TextScaling_Handheld BodyFontSize CalloutFontSize DetailFontSize CollapsedChatHudBgOpacity CollapsedChatMenuBgOpacity"),
    (314, "HUD • High Contrast", "HighVisibilityModeInteractables HighVisibilityModeSoundAssist BRSquadmateOutline MPTeammateOutline"),
    (317, "HUD • Map & Compass", "CompassTacmapRetainZoomLevel CompassVis_sp MinimapIconScalePercent MinimapInfoVisibility MinimapScalePercent MinimapStyle DirectionalCompassType DirectionalCompassTypeBR"),
    (324, "HUD • Crosshairs", "DynamicCrosshairEnabled HitmarkerAlpha HitMarkerDisplay HitMarkerSize ReticleColorIndex"),
    (328, "HUD • Layout", "HUDHorizBound HUDVertBound HUDInfoVisibility HudLayoutIndex HudVisibility EnableHUD appliedhudlayoutindex_wz appliedhudthemeindex_wz ThemeHueShift_wz HUDMotion ParallaxEffects"),
    (328, "HUD • Widgets", "AmmoCounterOpacityPercent CustomKillfeedDisplayTimeDMZ DamageNumbersMP DisplayNameTag EnableKillstreakMinimalMode EquipmentPanelOpacityPercent InvalidCmdHintBlinkInterval InvalidCmdHintDuration MedalNotificationVis_OB NotificationFeedOpacityPercent PickUpFeedVis ScoreVis_OB ScoreVis_ZM ShowSoundMuted ShowVoiceChatMuted SortKillstreaksByEarned SquadUIVisibility SquadVis TakeCoverWarnings"),
    (328, "HUD • Match Updates", "callout_splash_callout_messaging_toggle callout_splash_category_down_dropdown callout_splash_category_down_toggle callout_splash_visibility_preset splashes_messaging_expander_preset splashes_update_bounty_setting_dmz"),
    (342, "Telemetry", "DisplayTelemetryBandwidth DisplayTelemetryBatteryStatus DisplayTelemetryBatteryStatus_Handheld ShowFPSCounter"),
    (346, "Menu", "UseOSCursors SkipSeasonIntroVideo SkipSeasonVideo PlaylistDetailsHide InitialGameMode"),
    (346, "Menu • Loading Screens", "loadingScreen_is_hint_overlay_hidden loadingScreen_is_showing_seasonal_milestones loadingScreen_is_showing_stat"),
    (348, "Content Filters", "BloodLimit BloodLimitInterval ShowBlood"),
    (356, "Privacy", "AppearOffline AlwaysBlockClanInvites TwitchIdentityEnabled"),
    (368, "Notification Alerts", "DisplayInviteNotification MuteAllNotifications"),
)
NAMES = {name: (after, group) for after, group, names in ADDITIONS for name in names.split()}
NAMES.update({"Handheld Fov": (254,"Field of View"), "Display Gamma":(202,"Display")})
RENAMED = {
    "TargetHorizontalFoVSp": "Campaign Field of View",
    "ViewHorzCustomSensitivity": "Custom Horizontal Sensitivity",
    "ViewVertCustomSensitivity": "Custom Vertical Sensitivity",
    "AutoHangShouldMantleGamepad": "Mantle from Ledge Hang",
    "AutoHangShouldMantleKeyboard": "Mantle from Ledge Hang",
    "ThirdPersonADSCorrectionLockOnGpad": "3rd Person ADS Correction Lock-On",
    "GpadCustomButtonsConfigEnabled": "Custom Button Layout",
    "CutParachuteInputSharedKBMEnabled": "Shared Cut Parachute Input",
    "FreeLookParachuteInputSharedKBMEnabled": "Shared Parachute Free Look Input",
    "OpenParachuteInputSharedKBMEnabled": "Shared Open Parachute Input",
    "Camera_smooth_factor": "Camera Smoothing",
    "UseAnonymizationSelf": "Hide My Identity",
    "EnableEquipmentMinimalMode": "Minimal Equipment Display",
    "Freecam_default_fov": "Free Camera Field of View",
    "AimAssistFOVScale": "Aim Assist FOV Scaling",
    "HUDHorizBound": "Horizontal HUD Bounds",
    "HUDVertBound": "Vertical HUD Bounds",
    "SndHitMarkerAlias": "Hit Marker Sound",
    "MountPullAwayEnabledKBM": "Weapon Mount Pull Away",
    "MountPullAwayEnabledGamepad": "Weapon Mount Pull Away",
    "ActiveRollAutoMountaineerGpad": "Combat Roll • Automatic Climb",
    "ActiveRollAutoMountaineerKBM": "Combat Roll • Automatic Climb",
    "Freecam_gamepad_sensitivity": "Free Camera Controller Sensitivity",
    "Freecam_mouse_sensitivity": "Free Camera Mouse Sensitivity",
}
MODES = {"zm":"Zombies", "ob":"Co-Op", "wz":"Warzone", "mp":"Multiplayer", "sp":"Campaign"}
# Modern Warfare 4 wording where the January 2025 (Black Ops 6) captures differ. Labels only.
MW4 = {
    "S067": "Killstreak Vehicle Control Mode",
    "S170": "Killstreak Vehicle Control Mode",
    "S096": "Button Layout",
    "S141": "Motion Sensor Function Behavior",
    "S189": "Tac-Sprint Cancels Reload",
    "O078": "Tac-Sprint Cancels Reload",
    "S200": "SDR Calibration",
    "S223": "Ray Tracing",
    "S224": "Ray Tracing Denoiser",
    "S230": "Detail Quality",
    "S242": "Occlusion and Screen Space Lighting",
    "S276": "Game Chat Voice",
    "S283": "Mute Yourself When Connecting to Chat Channel",
    "S316": "Minimap Shape",
    "S317": "Minimap Rotation",
    "S356": "Chat Channel Invites",
    "O259": "Streamer Mode Plus",
}
# Additional rows that MW4 guides list on the standard pages. Shown without the Hidden settings switch.
STANDARD = frozenset(
    "O031 O032 O037 O039 O041 O051 O059 O071 O074 O076 O077 O078 O079 O080 O081 O082 O083 O084 "
    "O090 O259 O263 O264 O267 O268".split() + ["O%03d" % n for n in range(7, 30)])


def title(name):
    if name.startswith("ColorCustomization") and name.endswith("AdvancedColor"):
        return name[len("ColorCustomization"):-len("AdvancedColor")].replace("Squad","Squad ")
    if name in RENAMED:
        return RENAMED[name]
    text = re.sub(r"^(Freecam|Orbitalcam|Aerialcam|CoDCaster|Codcaster)_", "", name)
    text = re.sub(r"(KBM|Keyboard|Gpad|Gamepad)$", "", text)
    text = re.sub(r"([a-z0-9])([A-Z])|([A-Z])([A-Z][a-z])", r"\1\3 \2\4", text.replace("_"," "))
    def word(s):
        return {"fov":"FOV","ads":"ADS","gpad":"Controller","gamepad":"Controller","sp":"Campaign",
                "kbm":"Keyboard & Mouse","vis":"Visibility","horz":"Horizontal","vert":"Vertical",
                "br":"Battle Royale","ui":"UI","hud":"HUD","fx":"FX","dof":"Depth of Field",
                "hdr":"HDR","amd":"AMD","gpu":"GPU","os":"OS","wz":"Warzone",
                "aa":"AA","dlss":"DLSS","mp":"Multiplayer","dmz":"DMZ","tacmap":"Tac Map",
                "fps":"FPS","zm":"Zombies","ob":"Co-Op","ftue":"Introduction"}.get(
                    s.lower(), s if s.isupper() else s.capitalize())
    return " ".join(word(s) for s in text.split())


def branch(name):
    if name in NAMES:
        return NAMES[name]
    if name.startswith("ColorCustomization") and name.endswith("AdvancedColor"):
        return 314, "HUD • Advanced Colors"
    if name.startswith("Receive") and name.endswith("Notifications"):
        return 368, "Notification Alerts"
    if name.startswith(("Freecam_", "Orbitalcam_", "Aerialcam_")):
        return 263, "Camera • " + {"Freecam":"Free Camera","Orbitalcam":"Orbital Camera",
                                  "Aerialcam":"Aerial Camera"}[name.split("_")[0]]
    if name.lower().startswith(("codcaster_", "br_codcaster_")):
        if name.endswith(("_name","_acronym","_unlocked")) and "_team_" in name:
            return None
        if "starting_camera" in name:
            return 263, "Camera • CODCaster"
        if "_team_" in name:
            return 328, "HUD • CODCaster Teams"
        return 328, "HUD • CODCaster"
    if "Touch" in name:
        if re.search("View|Sensitivity|Invert|AimAssist|ADSTiming|ToggleADS",name):
            return 142, "Touch • Aiming"
        if re.search("Mantle|Crouch|Forward|Turn|Door|Ladder|Parachute|Joystick",name):
            return 173, "Touch • Movement"
        return 198, "Touch • Combat"
    if name.startswith(("AutoFire", "Autofire", "AutoGrab")):
        return 192, "Combat Behaviors • Shared Controls"


def extras(pages, controls):
    """One placement per remaining record. No writes, player values or promotion of uncertain names."""
    used = {sid for p in pages if p["rid"].startswith("S") and p["evidence"] not in ("candidate","shared","none")
            for sid in p["ids"]}
    result = []

    def add(after, section, label, ids, rid, evidence):
        anchor = "S%03d" % after
        page = PAGES[anchor][0]
        result.append(dict(tab=page["tab"], subtab=page["subtab"], section=section, parent="",
                           label=label, ids=ids, variants=len(ids), rid=rid, after=anchor,
                           evidence=evidence, extra=True, standard=rid in STANDARD))
        used.update(ids)

    for p in pages:
        rid = p["rid"]
        if rid[0] not in "OR":
            continue
        ids = [s for s in p["ids"] if s not in used]
        if not ids:
            continue
        if rid == "R316":
            after, section = 317, "HUD • Map & Compass"
        else:
            n = int(rid[1:])
            match = next(((a,g) for lo,hi,a,g in REGISTRY if lo <= n <= hi),None)
            if not match:
                continue
            after, section = match
        name = controls[ids[0]]["name"]
        label = MW4.get(rid) or RENAMED.get(name,p["label"])
        if label == name or re.search(r"[a-z][A-Z]", label):
            label = title(name)
        suffix = name.rsplit("_",1)[-1].lower()
        if suffix in MODES and MODES[suffix] not in label and MODES[suffix] not in section:
            label += " (" + MODES[suffix] + ")"
        if "Opacity" in name and "Opacity" not in label:
            label += " Opacity"
        add(after, section, label, ids, rid, p["evidence"])

    groups = defaultdict(list)
    for sid, c in controls.items():
        if sid in used or c["confidence"] == "unidentified":
            continue
        dest = branch(c["name"])
        if dest:
            groups[(*dest,c["name"])].append(sid)
    for (after,section,name),ids in groups.items():
        add(after, section, title(name), ids, "H" + str(len(result)), "suggested")
    return sorted(result, key=lambda p:(p["after"], p["section"]))
