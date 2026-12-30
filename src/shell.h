#ifndef FLASHLITE_SHELL_H
#define FLASHLITE_SHELL_H
#include <windows.h>
#include "user_store.h"
#include "diagnostics.h"
#include "memory_policy.h"
#define FL_WIRE_STATUS 0x464c5302
#define FL_WIRE_NAVIGATE 0x464c4e02
#define FL_WIRE_SWF 0x464c4602
#define FL_SHELL_STATUS_VERSION 14
#define WM_FL_CONTROL (WM_APP+71)
#define WM_FL_SHELL (WM_APP+72)
#define WM_FL_ARENA_QUICK (WM_APP+111)
enum {FL_CONTROL_BACK=1,FL_CONTROL_FORWARD,FL_CONTROL_RELOAD,FL_CONTROL_HOME,FL_CONTROL_SWF,
      FL_CONTROL_SPEED,FL_CONTROL_PAGE,FL_CONTROL_CLOSE_PAGE,FL_CONTROL_FOCUS,FL_CONTROL_ZOOM,FL_CONTROL_DISPLAY,FL_CONTROL_AUDIO_ACTIVE,
      FL_CONTROL_GC_QUERY,FL_CONTROL_GC_REQUEST,FL_CONTROL_GC_OBSERVATION,FL_CONTROL_QUALITY,FL_CONTROL_BATTLE_BACKGROUND,FL_CONTROL_WORLD_BACKGROUND,FL_CONTROL_NO_OTHER_PLAYERS,FL_CONTROL_PRESENTATION_ACTIVE,FL_CONTROL_BLUR,FL_CONTROL_ALL_MAP_BACKGROUNDS,FL_CONTROL_NATIVE_GATES,FL_CONTROL_NATIVE_GATES_STOP,FL_CONTROL_SPEED_QUERY,FL_CONTROL_TEMP_SPEED,FL_CONTROL_REPLAY_SAVE,FL_CONTROL_FIRST_STOP};
enum {FL_SHELL_ADDRESS=1,FL_SHELL_FULLSCREEN,FL_SHELL_SWF,FL_SHELL_DIAGNOSTICS,FL_SHELL_BLUR,FL_SHELL_HELPER_NEXT,FL_SHELL_HELPER_VIEW_NEXT,FL_SHELL_HELPER_VIEW_END,FL_SHELL_HELPER_RUN_BEGIN,FL_SHELL_HOME_DAILY,FL_SHELL_HOME_PAINTED};
typedef struct {
    DWORD version;int back,forward,flash,pages,page,speed_index,zoom_percent,zoom_actual;
    int reserved_renderer[2];
    int reserved_runtime[3];
    int connection;
    int quality,quality_actual,quality_failed;
    int battle_background,battle_background_hits;
    int world_background,world_background_hits;
    int all_map_backgrounds,map_background_module_hits;
    int no_other_players,no_other_players_hits;
    FLMemoryStatus memory;
    FLMemoryPolicyStatus memory_policy;
    wchar_t profile[40],url[4096],title[160],state[180],page_titles[32][100];
} FLShellStatus;
int fl_shell_run(HINSTANCE instance,const wchar_t *app_dir,const wchar_t *home_url,
                 const wchar_t *initial_url,const wchar_t *profile_id,
                 int isolated,const wchar_t *test_group,const wchar_t *test_url);
void fl_modern_window(HWND window);
void fl_paint_button(const DRAWITEMSTRUCT *item,HFONT font,int accent);
HBRUSH fl_panel_brush(void);
#endif
