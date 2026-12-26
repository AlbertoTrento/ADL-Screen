#ifndef __PRINT_STATUS_PANEL_H__
#define __PRINT_STATUS_PANEL_H__

#include "websocket_client.h"
#include "notify_consumer.h"
#include "button_container.h"
#include "image_label.h"
#include "finetune_panel.h"
#include "mini_print_status.h"
#include "lvgl/lvgl.h"

#include <mutex>
#include <ctime>
#include <functional>
#include <map>
#include <string>
#include <vector>
#include <utility>

class PrintStatusPanel : public NotifyConsumer {
 public:
  /* PrintStatusPanel(KWebSocketClient &ws, std::mutex &lock, json &j); */
  PrintStatusPanel(KWebSocketClient &ws, std::mutex &lock, lv_obj_t *mini_parent);
  ~PrintStatusPanel();

  void init(json &fans);
  void reset();
  void populate();
  void foreground();
  void background();
  void set_back_home_callback(const std::function<void()> &callback);

  void handle_metadata(const std::string &gcode_file, json &j);
  void handle_callback(lv_event_t *event);
  void handle_action(lv_event_t *event);
  // "Exclude objects" button: enabled only when the print has two or more labeled objects.
  void set_exclude_action(std::function<void()> action) { exclude_action = action; }
  void set_exclude_count(size_t count);
  void update_status_label(const std::string &status);
  void update_clock();
  
  static void _handle_action(lv_event_t *event) {
    PrintStatusPanel *panel = (PrintStatusPanel*)event->user_data;
    panel->handle_action(event);
  }

  static void _handle_callback(lv_event_t *event) {
    PrintStatusPanel *panel = (PrintStatusPanel*)event->user_data;
    panel->handle_callback(event);
  };

  // Anteprima grande: si apre toccando l'anteprima e si chiude toccandola di nuovo.
  void open_big_preview();
  void close_big_preview();
  static void _big_preview_cb(lv_event_t *event) {
    PrintStatusPanel *panel = (PrintStatusPanel*)event->user_data;
    if (lv_event_get_current_target(event) == panel->thumbnail_cont) {
      panel->open_big_preview();
    } else {
      panel->close_big_preview();
    }
  }

  static void _update_clock_cb(lv_timer_t *timer) {
    PrintStatusPanel *panel = static_cast<PrintStatusPanel *>(timer->user_data);
    panel->update_clock();
  }

  void consume(json &j);
  void update_time_progress(uint32_t time_passed);
  // Avanzamento della stampa da 0 a 1: la percentuale a tempo scritta da Orca (M73) se il file ce l'ha,
  // altrimenti la parte di G-code gia' letta.
  double job_progress();
  void update_flow_rate(double filament_used);
  void update_layers(json &info);
  int max_layer(json &info);
  int current_layer(json &info);

  FineTunePanel &get_finetune_panel();
  MiniPrintStatus &get_mini_print_status() { return mini_print_status; }

 private:
  KWebSocketClient &ws;
  FineTunePanel finetune_panel;
  MiniPrintStatus mini_print_status;

  // PowerUI action buttons (line icon and text on one line). The ButtonContainers below stay hidden: they keep the
  // confirmation prompts and the state the rest of the code already uses.
  lv_obj_t *act_pause = NULL;
  lv_obj_t *act_resume = NULL;
  lv_obj_t *act_cancel = NULL;
  lv_obj_t *act_tune = NULL;
  lv_obj_t *act_exclude = NULL;
  lv_obj_t *act_estop = NULL;
  std::function<void()> exclude_action;
  void update_pause_resume(bool paused);
  bool prompt_enabled();
  // Asks "Cancel the print?" with the PowerUI confirmation card; the print is cancelled only if it is confirmed.
  void confirm_cancel();
  lv_obj_t *status_cont;
  lv_obj_t *title_bar;
  lv_obj_t *title_label;
  lv_obj_t *time_label;
  lv_timer_t *clock_timer;
  lv_obj_t *buttons_cont;
  lv_obj_t *pause_cancel_group;
  lv_obj_t *secondary_buttons_group;
  ButtonContainer finetune_btn;
  ButtonContainer pause_btn;
  ButtonContainer resume_btn;
  ButtonContainer cancel_btn;
  ButtonContainer emergency_btn;
  lv_obj_t *pbar_cont;
  lv_obj_t *progress_bar;
  lv_obj_t *progress_label;
  lv_obj_t *status_label;
  lv_obj_t *thumbnail_cont;
  lv_obj_t *file_cont;
  lv_obj_t *file_icon;
  lv_obj_t *file_label;
  lv_obj_t *thumbnail;
  // Immagine piu' grande del file (per l'anteprima a tutto schermo) e la finestra che la mostra.
  std::string big_thumb_path;
  size_t big_thumb_width = 0;
  lv_obj_t *big_preview = NULL;
  lv_obj_t *detail_cont;
  std::function<void()> back_home_callback;

  ImageLabel extruder_temp;
  ImageLabel bed_temp;
  ImageLabel print_speed;
  ImageLabel z_offset;
  ImageLabel flow_rate;
  ImageLabel layers;
  ImageLabel fan0;
  ImageLabel elapsed;
  /* ImageLabel fan1; */
  ImageLabel time_left;
  /* ImageLabel fan2; */

  /* json &metadata; */
  uint32_t estimated_time_s;
  // M73 R: byte dopo il comando e secondi rimanenti indicati dallo slicer.
  // L'indice viene letto una sola volta per file e non contiene i movimenti del G-code.
  std::string remaining_gcode_file;
  std::vector<std::pair<uint64_t, uint32_t>> remaining_gcode_times;
  // Posizioni dei cambi layer reali: indipendenti dalla quota Z e dagli Z-hop.
  std::vector<uint64_t> gcode_layer_positions;
  void load_remaining_gcode_times(const std::string &filename);
  // Byte del G-code vero (dopo l'intestazione e le miniature) e primo punto misurato della stampa:
  // il tempo rimanente si calcola dal ritmo reale da quel punto in poi, senza il riscaldamento.
  uint64_t gcode_start_byte = 0;
  uint64_t gcode_end_byte = 0;
  double first_progress = -1.0;
  // Diventa vero quando la percentuale di Orca (M73) si stacca da quella dei byte: il file ce l'ha.
  bool slicer_progress = false;
  uint32_t first_passed = 0;

  // flow rate
  std::time_t flow_ts;
  double last_filament_used;
  double filament_diameter;
  double flow;
  int extruder_target;
  int heater_bed_target;
  json current_file;

  std::map<std::string, int> fan_speeds;
};

#endif // __PRINT_STATUS_PANEL_H__
