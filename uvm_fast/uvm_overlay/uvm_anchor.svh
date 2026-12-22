// uvm_fast: never executed. It names what UVM templates and functions need, so that the C++ of the library is the same for every project.
event uvm_anchor_ev;
class uvm_anchor_item extends uvm_sequence_item;
  `uvm_object_utils(uvm_anchor_item)
  virtual function void set_name(string name); void'(process::self()); super.set_name(name); endfunction
  virtual function string get_name(); void'(process::self()); return super.get_name(); endfunction
  virtual function string get_full_name(); void'(process::self()); return super.get_full_name(); endfunction
  virtual function int get_inst_id(); void'(process::self()); return super.get_inst_id(); endfunction
  virtual function void do_print(uvm_printer printer); void'(process::self()); super.do_print(printer); endfunction
  virtual function string convert2string(); void'(process::self()); return super.convert2string(); endfunction
  virtual function void do_record(uvm_recorder recorder); void'(process::self()); super.do_record(recorder); endfunction
  virtual function void do_copy(uvm_object rhs); void'(process::self()); super.do_copy(rhs); endfunction
  virtual function bit do_compare(uvm_object rhs, uvm_comparer comparer); void'(process::self()); return super.do_compare(rhs, comparer); endfunction
  virtual function void do_pack(uvm_packer packer); void'(process::self()); super.do_pack(packer); endfunction
  virtual function void do_unpack(uvm_packer packer); void'(process::self()); super.do_unpack(packer); endfunction
  virtual function void do_execute_op( uvm_field_op op); void'(process::self()); super.do_execute_op(op); endfunction
  virtual function void m_unsupported_set_local(uvm_resource_base rsrc); void'(process::self()); super.m_unsupported_set_local(rsrc); endfunction
  virtual function void __m_uvm_field_automation(uvm_object tmp_data__, uvm_field_flag_t what__, string str__); void'(process::self()); super.__m_uvm_field_automation(tmp_data__, what__, str__); endfunction
  protected virtual function uvm_report_object m_get_report_object(); void'(process::self()); return super.m_get_report_object(); endfunction
  virtual function void set_int_local(string field_name, uvm_bitstream_t value, bit recurse=1); void'(process::self()); super.set_int_local(field_name, value, recurse); endfunction
  virtual function void set_string_local(string field_name, string value, bit recurse=1); void'(process::self()); super.set_string_local(field_name, value, recurse); endfunction
  virtual function void set_object_local(string field_name, uvm_object value, bit clone=1, bit recurse=1); void'(process::self()); super.set_object_local(field_name, value, clone, recurse); endfunction
  rand bit [7:0] r; constraint c_r { r > 3; }
  function new(string name=""); super.new(name); endfunction
endclass
class uvm_anchor_seq extends uvm_sequence #(uvm_sequence_item);
  virtual function bit get_randomize_enabled(); void'(process::self()); return super.get_randomize_enabled(); endfunction
  virtual function void set_randomize_enabled(bit enable); void'(process::self()); super.set_randomize_enabled(enable); endfunction
  virtual function bit is_item(); void'(process::self()); return super.is_item(); endfunction
  virtual task  start(uvm_sequencer_base sequencer, uvm_sequence_base parent_sequence = null, int this_priority = -1, bit call_pre_post = 1); void'(process::self()); #1; @(uvm_anchor_ev); super.start(sequencer, parent_sequence, this_priority, call_pre_post); endtask
  virtual task  pre_start(); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_start(); endtask
  virtual task  pre_body(); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_body(); endtask
  virtual task  pre_do(bit is_item); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_do(is_item); endtask
  virtual function void mid_do(uvm_sequence_item this_item); void'(process::self()); super.mid_do(this_item); endfunction
  virtual task  body(); void'(process::self()); #1; @(uvm_anchor_ev); super.body(); endtask
  virtual function void post_do(uvm_sequence_item this_item); void'(process::self()); super.post_do(this_item); endfunction
  virtual task  post_body(); void'(process::self()); #1; @(uvm_anchor_ev); super.post_body(); endtask
  virtual task  post_start(); void'(process::self()); #1; @(uvm_anchor_ev); super.post_start(); endtask
  virtual function bit is_relevant(); void'(process::self()); return super.is_relevant(); endfunction
  virtual task  wait_for_relevant(); void'(process::self()); #1; @(uvm_anchor_ev); super.wait_for_relevant(); endtask
  virtual function void do_kill(); void'(process::self()); super.do_kill(); endfunction
  virtual task  start_item(uvm_sequence_item item, int set_priority = -1, uvm_sequencer_base sequencer=null); void'(process::self()); #1; @(uvm_anchor_ev); super.start_item(item, set_priority, sequencer); endtask
  virtual task  finish_item(uvm_sequence_item item, int set_priority = -1); void'(process::self()); #1; @(uvm_anchor_ev); super.finish_item(item, set_priority); endtask
  virtual task  wait_for_grant(int item_priority = -1, bit lock_request = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.wait_for_grant(item_priority, lock_request); endtask
  virtual function void send_request(uvm_sequence_item request, bit rerandomize = 0); void'(process::self()); super.send_request(request, rerandomize); endfunction
  virtual task  wait_for_item_done(int transaction_id = -1); void'(process::self()); #1; @(uvm_anchor_ev); super.wait_for_item_done(transaction_id); endtask
  virtual function void response_handler(uvm_sequence_item response); void'(process::self()); super.response_handler(response); endfunction
  virtual function void clear_response_queue(); void'(process::self()); super.clear_response_queue(); endfunction
  virtual function void put_base_response(input uvm_sequence_item response); void'(process::self()); super.put_base_response(response); endfunction
  virtual function void put_response(uvm_sequence_item response_item); void'(process::self()); super.put_response(response_item); endfunction
  virtual task  get_base_response(output uvm_sequence_item response, input int transaction_id = -1); void'(process::self()); #1; @(uvm_anchor_ev); super.get_base_response(response, transaction_id); endtask
  rand bit [7:0] r; constraint c_r { r > 3; }
  function new(string name=""); super.new(name); endfunction
  uvm_anchor_item it; task go(); start_item(it); finish_item(it); start(null); endtask
endclass
class uvm_anchor_comp extends uvm_component;
  `uvm_component_utils(uvm_anchor_comp)
  virtual function uvm_component get_parent(); void'(process::self()); return super.get_parent(); endfunction
  virtual function string get_full_name(); void'(process::self()); return super.get_full_name(); endfunction
  virtual function void set_name(string name); void'(process::self()); super.set_name(name); endfunction
  virtual function void build_phase(uvm_phase phase); void'(process::self()); super.build_phase(phase); endfunction
  virtual function void connect_phase(uvm_phase phase); void'(process::self()); super.connect_phase(phase); endfunction
  virtual function void end_of_elaboration_phase(uvm_phase phase); void'(process::self()); super.end_of_elaboration_phase(phase); endfunction
  virtual function void start_of_simulation_phase(uvm_phase phase); void'(process::self()); super.start_of_simulation_phase(phase); endfunction
  virtual task  run_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.run_phase(phase); endtask
  virtual task  pre_reset_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_reset_phase(phase); endtask
  virtual task  reset_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.reset_phase(phase); endtask
  virtual task  post_reset_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.post_reset_phase(phase); endtask
  virtual task  pre_configure_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_configure_phase(phase); endtask
  virtual task  configure_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.configure_phase(phase); endtask
  virtual task  post_configure_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.post_configure_phase(phase); endtask
  virtual task  pre_main_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_main_phase(phase); endtask
  virtual task  main_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.main_phase(phase); endtask
  virtual task  post_main_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.post_main_phase(phase); endtask
  virtual task  pre_shutdown_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_shutdown_phase(phase); endtask
  virtual task  shutdown_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.shutdown_phase(phase); endtask
  virtual task  post_shutdown_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.post_shutdown_phase(phase); endtask
  virtual function void extract_phase(uvm_phase phase); void'(process::self()); super.extract_phase(phase); endfunction
  virtual function void check_phase(uvm_phase phase); void'(process::self()); super.check_phase(phase); endfunction
  virtual function void report_phase(uvm_phase phase); void'(process::self()); super.report_phase(phase); endfunction
  virtual function void final_phase(uvm_phase phase); void'(process::self()); super.final_phase(phase); endfunction
  virtual function void phase_started(uvm_phase phase); void'(process::self()); super.phase_started(phase); endfunction
  virtual function void phase_ready_to_end(uvm_phase phase); void'(process::self()); super.phase_ready_to_end(phase); endfunction
  virtual function void phase_ended(uvm_phase phase); void'(process::self()); super.phase_ended(phase); endfunction
  protected virtual function void define_domain(uvm_domain domain); void'(process::self()); super.define_domain(domain); endfunction
  virtual function void build(); void'(process::self()); super.build(); endfunction
  virtual function void connect(); void'(process::self()); super.connect(); endfunction
  virtual function void end_of_elaboration(); void'(process::self()); super.end_of_elaboration(); endfunction
  virtual function void start_of_simulation(); void'(process::self()); super.start_of_simulation(); endfunction
  virtual task  run(); void'(process::self()); #1; @(uvm_anchor_ev); super.run(); endtask
  virtual function void extract(); void'(process::self()); super.extract(); endfunction
  virtual function void check(); void'(process::self()); super.check(); endfunction
  virtual function void report(); void'(process::self()); super.report(); endfunction
  virtual task  suspend(); void'(process::self()); #1; @(uvm_anchor_ev); super.suspend(); endtask
  virtual task  resume(); void'(process::self()); #1; @(uvm_anchor_ev); super.resume(); endtask
  virtual function void resolve_bindings(); void'(process::self()); super.resolve_bindings(); endfunction
  virtual function void set_config_int(string inst_name, string field_name, uvm_bitstream_t value); void'(process::self()); super.set_config_int(inst_name, field_name, value); endfunction
  virtual function void set_config_string(string inst_name, string field_name, string value); void'(process::self()); super.set_config_string(inst_name, field_name, value); endfunction
  virtual function void set_config_object(string inst_name, string field_name, uvm_object value, bit clone=1); void'(process::self()); super.set_config_object(inst_name, field_name, value, clone); endfunction
  virtual function bit get_config_int(string field_name, inout uvm_bitstream_t value); void'(process::self()); return super.get_config_int(field_name, value); endfunction
  virtual function bit get_config_string(string field_name, inout string value); void'(process::self()); return super.get_config_string(field_name, value); endfunction
  virtual function bit get_config_object(string field_name, inout uvm_object value, input bit clone=1); void'(process::self()); return super.get_config_object(field_name, value, clone); endfunction
  virtual function void apply_config_settings(bit verbose = 0); void'(process::self()); super.apply_config_settings(verbose); endfunction
  virtual function bit use_automatic_config(); void'(process::self()); return super.use_automatic_config(); endfunction
  virtual function void raised(uvm_objection objection, uvm_object source_obj, string description, int count); void'(process::self()); super.raised(objection, source_obj, description, count); endfunction
  virtual function void dropped(uvm_objection objection, uvm_object source_obj, string description, int count); void'(process::self()); super.dropped(objection, source_obj, description, count); endfunction
  virtual task  all_dropped(uvm_objection objection, uvm_object source_obj, string description, int count); void'(process::self()); #1; @(uvm_anchor_ev); super.all_dropped(objection, source_obj, description, count); endtask
  virtual function void pre_abort(); void'(process::self()); super.pre_abort(); endfunction
  protected virtual function void do_accept_tr(uvm_transaction tr); void'(process::self()); super.do_accept_tr(tr); endfunction
  protected virtual function void do_begin_tr(uvm_transaction tr, string stream_name, int tr_handle); void'(process::self()); super.do_begin_tr(tr, stream_name, tr_handle); endfunction
  protected virtual function void do_end_tr(uvm_transaction tr, int tr_handle); void'(process::self()); super.do_end_tr(tr, tr_handle); endfunction
  virtual function uvm_tr_stream get_tr_stream(string name, string stream_type_name=""); void'(process::self()); return super.get_tr_stream(name, stream_type_name); endfunction
  virtual function void free_tr_stream(uvm_tr_stream stream); void'(process::self()); super.free_tr_stream(stream); endfunction
  virtual function void do_execute_op( uvm_field_op op ); void'(process::self()); super.do_execute_op(op); endfunction
  virtual function config_mode_t apply_config_settings_mode(); void'(process::self()); return super.apply_config_settings_mode(); endfunction
  virtual function uvm_tr_database get_tr_database(); void'(process::self()); return super.get_tr_database(); endfunction
  virtual function void set_tr_database(uvm_tr_database db); void'(process::self()); super.set_tr_database(db); endfunction
  protected virtual function bit m_add_child(uvm_component child); void'(process::self()); return super.m_add_child(child); endfunction
  virtual function void flush(); void'(process::self()); super.flush(); endfunction
  virtual function bit get_recording_enabled(); void'(process::self()); return super.get_recording_enabled(); endfunction
  virtual function void set_recording_enabled(bit enabled); void'(process::self()); super.set_recording_enabled(enabled); endfunction
  virtual function void set_recording_enabled_hier(bit enabled); void'(process::self()); super.set_recording_enabled_hier(enabled); endfunction
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
class uvm_anchor_driver extends uvm_driver #(uvm_sequence_item);
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
class uvm_anchor_sequencer extends uvm_sequencer #(uvm_sequence_item);
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
class uvm_anchor_monitor extends uvm_monitor;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
class uvm_anchor_agent extends uvm_agent;
  virtual function uvm_active_passive_enum get_is_active(); void'(process::self()); return super.get_is_active(); endfunction
  virtual function uvm_component get_parent(); void'(process::self()); return super.get_parent(); endfunction
  virtual function string get_full_name(); void'(process::self()); return super.get_full_name(); endfunction
  virtual function void set_name(string name); void'(process::self()); super.set_name(name); endfunction
  virtual function void build_phase(uvm_phase phase); void'(process::self()); super.build_phase(phase); endfunction
  virtual function void connect_phase(uvm_phase phase); void'(process::self()); super.connect_phase(phase); endfunction
  virtual function void end_of_elaboration_phase(uvm_phase phase); void'(process::self()); super.end_of_elaboration_phase(phase); endfunction
  virtual function void start_of_simulation_phase(uvm_phase phase); void'(process::self()); super.start_of_simulation_phase(phase); endfunction
  virtual task  run_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.run_phase(phase); endtask
  virtual task  pre_reset_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_reset_phase(phase); endtask
  virtual task  reset_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.reset_phase(phase); endtask
  virtual task  post_reset_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.post_reset_phase(phase); endtask
  virtual task  pre_configure_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_configure_phase(phase); endtask
  virtual task  configure_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.configure_phase(phase); endtask
  virtual task  post_configure_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.post_configure_phase(phase); endtask
  virtual task  pre_main_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_main_phase(phase); endtask
  virtual task  main_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.main_phase(phase); endtask
  virtual task  post_main_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.post_main_phase(phase); endtask
  virtual task  pre_shutdown_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_shutdown_phase(phase); endtask
  virtual task  shutdown_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.shutdown_phase(phase); endtask
  virtual task  post_shutdown_phase(uvm_phase phase); void'(process::self()); #1; @(uvm_anchor_ev); super.post_shutdown_phase(phase); endtask
  virtual function void extract_phase(uvm_phase phase); void'(process::self()); super.extract_phase(phase); endfunction
  virtual function void check_phase(uvm_phase phase); void'(process::self()); super.check_phase(phase); endfunction
  virtual function void report_phase(uvm_phase phase); void'(process::self()); super.report_phase(phase); endfunction
  virtual function void final_phase(uvm_phase phase); void'(process::self()); super.final_phase(phase); endfunction
  virtual function void phase_started(uvm_phase phase); void'(process::self()); super.phase_started(phase); endfunction
  virtual function void phase_ready_to_end(uvm_phase phase); void'(process::self()); super.phase_ready_to_end(phase); endfunction
  virtual function void phase_ended(uvm_phase phase); void'(process::self()); super.phase_ended(phase); endfunction
  protected virtual function void define_domain(uvm_domain domain); void'(process::self()); super.define_domain(domain); endfunction
  virtual function void build(); void'(process::self()); super.build(); endfunction
  virtual function void connect(); void'(process::self()); super.connect(); endfunction
  virtual function void end_of_elaboration(); void'(process::self()); super.end_of_elaboration(); endfunction
  virtual function void start_of_simulation(); void'(process::self()); super.start_of_simulation(); endfunction
  virtual task  run(); void'(process::self()); #1; @(uvm_anchor_ev); super.run(); endtask
  virtual function void extract(); void'(process::self()); super.extract(); endfunction
  virtual function void check(); void'(process::self()); super.check(); endfunction
  virtual function void report(); void'(process::self()); super.report(); endfunction
  virtual task  suspend(); void'(process::self()); #1; @(uvm_anchor_ev); super.suspend(); endtask
  virtual task  resume(); void'(process::self()); #1; @(uvm_anchor_ev); super.resume(); endtask
  virtual function void resolve_bindings(); void'(process::self()); super.resolve_bindings(); endfunction
  virtual function void set_config_int(string inst_name, string field_name, uvm_bitstream_t value); void'(process::self()); super.set_config_int(inst_name, field_name, value); endfunction
  virtual function void set_config_string(string inst_name, string field_name, string value); void'(process::self()); super.set_config_string(inst_name, field_name, value); endfunction
  virtual function void set_config_object(string inst_name, string field_name, uvm_object value, bit clone=1); void'(process::self()); super.set_config_object(inst_name, field_name, value, clone); endfunction
  virtual function bit get_config_int(string field_name, inout uvm_bitstream_t value); void'(process::self()); return super.get_config_int(field_name, value); endfunction
  virtual function bit get_config_string(string field_name, inout string value); void'(process::self()); return super.get_config_string(field_name, value); endfunction
  virtual function bit get_config_object(string field_name, inout uvm_object value, input bit clone=1); void'(process::self()); return super.get_config_object(field_name, value, clone); endfunction
  virtual function void apply_config_settings(bit verbose = 0); void'(process::self()); super.apply_config_settings(verbose); endfunction
  virtual function bit use_automatic_config(); void'(process::self()); return super.use_automatic_config(); endfunction
  virtual function void raised(uvm_objection objection, uvm_object source_obj, string description, int count); void'(process::self()); super.raised(objection, source_obj, description, count); endfunction
  virtual function void dropped(uvm_objection objection, uvm_object source_obj, string description, int count); void'(process::self()); super.dropped(objection, source_obj, description, count); endfunction
  virtual task  all_dropped(uvm_objection objection, uvm_object source_obj, string description, int count); void'(process::self()); #1; @(uvm_anchor_ev); super.all_dropped(objection, source_obj, description, count); endtask
  virtual function void pre_abort(); void'(process::self()); super.pre_abort(); endfunction
  protected virtual function void do_accept_tr(uvm_transaction tr); void'(process::self()); super.do_accept_tr(tr); endfunction
  protected virtual function void do_begin_tr(uvm_transaction tr, string stream_name, int tr_handle); void'(process::self()); super.do_begin_tr(tr, stream_name, tr_handle); endfunction
  protected virtual function void do_end_tr(uvm_transaction tr, int tr_handle); void'(process::self()); super.do_end_tr(tr, tr_handle); endfunction
  virtual function uvm_tr_stream get_tr_stream(string name, string stream_type_name=""); void'(process::self()); return super.get_tr_stream(name, stream_type_name); endfunction
  virtual function void free_tr_stream(uvm_tr_stream stream); void'(process::self()); super.free_tr_stream(stream); endfunction
  virtual function void do_execute_op( uvm_field_op op ); void'(process::self()); super.do_execute_op(op); endfunction
  virtual function config_mode_t apply_config_settings_mode(); void'(process::self()); return super.apply_config_settings_mode(); endfunction
  virtual function uvm_tr_database get_tr_database(); void'(process::self()); return super.get_tr_database(); endfunction
  virtual function void set_tr_database(uvm_tr_database db); void'(process::self()); super.set_tr_database(db); endfunction
  protected virtual function bit m_add_child(uvm_component child); void'(process::self()); return super.m_add_child(child); endfunction
  virtual function void flush(); void'(process::self()); super.flush(); endfunction
  virtual function bit get_recording_enabled(); void'(process::self()); return super.get_recording_enabled(); endfunction
  virtual function void set_recording_enabled(bit enabled); void'(process::self()); super.set_recording_enabled(enabled); endfunction
  virtual function void set_recording_enabled_hier(bit enabled); void'(process::self()); super.set_recording_enabled_hier(enabled); endfunction
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
class uvm_anchor_env extends uvm_env;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
class uvm_anchor_test extends uvm_test;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
class uvm_anchor_scoreboard extends uvm_scoreboard;
  function new(string name, uvm_component parent); super.new(name, parent); endfunction
endclass
class uvm_anchor_catcher extends uvm_report_catcher;
  function new(string name=""); super.new(name); endfunction
  function action_e catch(); set_severity(UVM_INFO); set_id(get_id()); set_message(get_message()); set_action(UVM_NO_ACTION); void'(process::self()); return THROW; endfunction
endclass
class uvm_anchor_cov;
  bit [1:0] v; covergroup cg; coverpoint v; endgroup
  function new(); cg = new; endfunction
endclass
task automatic uvm_anchor_api_uvm_component(uvm_component h);
    begin  void'(h.get_parent()); end
    begin  void'(h.get_full_name()); end
    begin uvm_component a0[$]; h.get_children(a0); end
    begin string a0; void'(h.get_child(a0)); end
    begin string a0; void'(h.get_next_child(a0)); end
    begin string a0; void'(h.get_first_child(a0)); end
    begin  void'(h.get_num_children()); end
    begin string a0; void'(h.has_child(a0)); end
    begin string a0; h.set_name(a0); end
    begin string a0; void'(h.lookup(a0)); end
    begin  void'(h.get_depth()); end
    begin uvm_phase a0; h.build_phase(a0); end
    begin uvm_phase a0; h.connect_phase(a0); end
    begin uvm_phase a0; h.end_of_elaboration_phase(a0); end
    begin uvm_phase a0; h.start_of_simulation_phase(a0); end
    begin uvm_phase a0; h.run_phase(a0); end
    begin uvm_phase a0; h.pre_reset_phase(a0); end
    begin uvm_phase a0; h.reset_phase(a0); end
    begin uvm_phase a0; h.post_reset_phase(a0); end
    begin uvm_phase a0; h.pre_configure_phase(a0); end
    begin uvm_phase a0; h.configure_phase(a0); end
    begin uvm_phase a0; h.post_configure_phase(a0); end
    begin uvm_phase a0; h.pre_main_phase(a0); end
    begin uvm_phase a0; h.main_phase(a0); end
    begin uvm_phase a0; h.post_main_phase(a0); end
    begin uvm_phase a0; h.pre_shutdown_phase(a0); end
    begin uvm_phase a0; h.shutdown_phase(a0); end
    begin uvm_phase a0; h.post_shutdown_phase(a0); end
    begin uvm_phase a0; h.extract_phase(a0); end
    begin uvm_phase a0; h.check_phase(a0); end
    begin uvm_phase a0; h.report_phase(a0); end
    begin uvm_phase a0; h.final_phase(a0); end
    begin uvm_phase a0; h.phase_started(a0); end
    begin uvm_phase a0; h.phase_ready_to_end(a0); end
    begin uvm_phase a0; h.phase_ended(a0); end
    begin uvm_domain a0; int a1; h.set_domain(a0, a1); end
    begin  void'(h.get_domain()); end
    begin uvm_phase a0; uvm_phase a1; int a2; h.set_phase_imp(a0, a1, a2); end
    begin  h.build(); end
    begin  h.connect(); end
    begin  h.end_of_elaboration(); end
    begin  h.start_of_simulation(); end
    begin  h.run(); end
    begin  h.extract(); end
    begin  h.check(); end
    begin  h.report(); end
    begin  h.suspend(); end
    begin  h.resume(); end
    begin  h.resolve_bindings(); end
    begin string a0; void'(h.massage_scope(a0)); end
    begin bit a0; h.check_config_usage(a0); end
    begin string a0; string a1; uvm_bitstream_t a2; h.set_config_int(a0, a1, a2); end
    begin string a0; string a1; string a2; h.set_config_string(a0, a1, a2); end
    begin string a0; string a1; uvm_object a2; bit a3; h.set_config_object(a0, a1, a2, a3); end
    begin string a0; uvm_bitstream_t a1; void'(h.get_config_int(a0, a1)); end
    begin string a0; string a1; void'(h.get_config_string(a0, a1)); end
    begin string a0; uvm_object a1; bit a2; void'(h.get_config_object(a0, a1, a2)); end
    begin bit a0; h.apply_config_settings(a0); end
    begin  void'(h.use_automatic_config()); end
    begin bit a0; bit a1; h.print_config(a0, a1); end
    begin string a0; uvm_component a1; bit a2; h.print_config_settings(a0, a1, a2); end
    begin bit a0; h.print_config_with_audit(a0); end
    begin uvm_objection a0; uvm_object a1; string a2; int a3; h.raised(a0, a1, a2, a3); end
    begin uvm_objection a0; uvm_object a1; string a2; int a3; h.dropped(a0, a1, a2, a3); end
    begin uvm_objection a0; uvm_object a1; string a2; int a3; h.all_dropped(a0, a1, a2, a3); end
    begin string a0; string a1; void'(h.create_component(a0, a1)); end
    begin string a0; string a1; void'(h.create_object(a0, a1)); end
    begin uvm_object_wrapper a0; uvm_object_wrapper a1; bit a2; h.set_type_override_by_type(a0, a1, a2); end
    begin string a0; uvm_object_wrapper a1; uvm_object_wrapper a2; h.set_inst_override_by_type(a0, a1, a2); end
    begin string a0; string a1; bit a2; h.set_type_override(a0, a1, a2); end
    begin string a0; string a1; string a2; h.set_inst_override(a0, a1, a2); end
    begin string a0; string a1; h.print_override_info(a0, a1); end
    begin string a0; int a1; h.set_report_id_verbosity_hier(a0, a1); end
    begin uvm_severity a0; string a1; int a2; h.set_report_severity_id_verbosity_hier(a0, a1, a2); end
    begin uvm_severity a0; uvm_action a1; h.set_report_severity_action_hier(a0, a1); end
    begin string a0; uvm_action a1; h.set_report_id_action_hier(a0, a1); end
    begin uvm_severity a0; string a1; uvm_action a2; h.set_report_severity_id_action_hier(a0, a1, a2); end
    begin UVM_FILE a0; h.set_report_default_file_hier(a0); end
    begin uvm_severity a0; UVM_FILE a1; h.set_report_severity_file_hier(a0, a1); end
    begin string a0; UVM_FILE a1; h.set_report_id_file_hier(a0, a1); end
    begin uvm_severity a0; string a1; UVM_FILE a2; h.set_report_severity_id_file_hier(a0, a1, a2); end
    begin int a0; h.set_report_verbosity_level_hier(a0); end
    begin  h.pre_abort(); end
    begin uvm_transaction a0; time a1; h.accept_tr(a0, a1); end
    begin uvm_transaction a0; string a1; string a2; string a3; time a4; int a5; void'(h.begin_tr(a0, a1, a2, a3, a4, a5)); end
    begin uvm_transaction a0; time a1; bit a2; h.end_tr(a0, a1, a2); end
    begin string a0; uvm_object a1; string a2; string a3; time a4; bit a5; void'(h.record_error_tr(a0, a1, a2, a3, a4, a5)); end
    begin string a0; uvm_object a1; string a2; string a3; time a4; bit a5; void'(h.record_event_tr(a0, a1, a2, a3, a4, a5)); end
    begin string a0; string a1; void'(h.get_tr_stream(a0, a1)); end
    begin uvm_tr_stream a0; h.free_tr_stream(a0); end
    begin uvm_field_op a0; h.do_execute_op(a0); end
    begin  void'(h.apply_config_settings_mode()); end
    begin  void'(h.get_tr_database()); end
    begin uvm_tr_database a0; h.set_tr_database(a0); end
    begin  h.do_resolve_bindings(); end
    begin  h.do_flush(); end
    begin  h.flush(); end
    begin string a0; void'(h.create(a0)); end
    begin  void'(h.clone()); end
    begin  void'(h.get_recording_enabled()); end
    begin bit a0; h.set_recording_enabled(a0); end
    begin bit a0; h.set_recording_enabled_hier(a0); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_transaction a0; int a1; string a2; string a3; string a4; time a5; void'(h.begin_child_tr(a0, a1, a2, a3, a4, a5)); end
endtask
task automatic uvm_anchor_api_uvm_object(uvm_object h);
    begin  void'(h.get_uvm_seeding()); end
    begin bit a0; h.set_uvm_seeding(a0); end
    begin  h.reseed(); end
    begin string a0; h.set_name(a0); end
    begin  void'(h.get_name()); end
    begin  void'(h.get_full_name()); end
    begin  void'(h.get_inst_id()); end
    begin  void'(h.get_inst_count()); end
    begin string a0; void'(h.create(a0)); end
    begin  void'(h.clone()); end
    begin uvm_printer a0; h.print(a0); end
    begin uvm_printer a0; void'(h.sprint(a0)); end
    begin uvm_printer a0; h.do_print(a0); end
    begin  void'(h.convert2string()); end
    begin uvm_recorder a0; h.record(a0); end
    begin uvm_recorder a0; h.do_record(a0); end
    begin uvm_object a0; uvm_copier a1; h.copy(a0, a1); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_object a0; uvm_comparer a1; void'(h.compare(a0, a1)); end
    begin uvm_object a0; uvm_comparer a1; void'(h.do_compare(a0, a1)); end
    begin bit a0[]; uvm_packer a1; void'(h.pack(a0, a1)); end
    begin byte unsigned a0[]; uvm_packer a1; void'(h.pack_bytes(a0, a1)); end
    begin int unsigned a0[]; uvm_packer a1; void'(h.pack_ints(a0, a1)); end
    begin longint unsigned a0[]; uvm_packer a1; void'(h.pack_longints(a0, a1)); end
    begin uvm_packer a0; h.do_pack(a0); end
    begin bit a0[]; uvm_packer a1; void'(h.unpack(a0, a1)); end
    begin byte unsigned a0[]; uvm_packer a1; void'(h.unpack_bytes(a0, a1)); end
    begin int unsigned a0[]; uvm_packer a1; void'(h.unpack_ints(a0, a1)); end
    begin longint unsigned a0[]; uvm_packer a1; void'(h.unpack_longints(a0, a1)); end
    begin uvm_packer a0; h.do_unpack(a0); end
    begin uvm_field_op a0; h.do_execute_op(a0); end
    begin string a0; uvm_bitstream_t a1; bit a2; h.set_int_local(a0, a1, a2); end
    begin string a0; string a1; bit a2; h.set_string_local(a0, a1, a2); end
    begin string a0; uvm_object a1; bit a2; bit a3; h.set_object_local(a0, a1, a2, a3); end
endtask
task automatic uvm_anchor_api_uvm_report_object(uvm_report_object h);
    begin  void'(h.uvm_get_report_object()); end
    begin int a0; uvm_severity a1; string a2; void'(h.uvm_report_enabled(a0, a1, a2)); end
    begin uvm_severity a0; string a1; string a2; int a3; string a4; int a5; string a6; bit a7; h.uvm_report(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin string a0; string a1; int a2; string a3; int a4; string a5; bit a6; h.uvm_report_info(a0, a1, a2, a3, a4, a5, a6); end
    begin string a0; string a1; int a2; string a3; int a4; string a5; bit a6; h.uvm_report_warning(a0, a1, a2, a3, a4, a5, a6); end
    begin string a0; string a1; int a2; string a3; int a4; string a5; bit a6; h.uvm_report_error(a0, a1, a2, a3, a4, a5, a6); end
    begin string a0; string a1; int a2; string a3; int a4; string a5; bit a6; h.uvm_report_fatal(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_report_message a0; h.uvm_process_report_message(a0); end
    begin uvm_severity a0; string a1; void'(h.get_report_verbosity_level(a0, a1)); end
    begin  void'(h.get_report_max_verbosity_level()); end
    begin int a0; h.set_report_verbosity_level(a0); end
    begin string a0; int a1; h.set_report_id_verbosity(a0, a1); end
    begin uvm_severity a0; string a1; int a2; h.set_report_severity_id_verbosity(a0, a1, a2); end
    begin uvm_severity a0; string a1; void'(h.get_report_action(a0, a1)); end
    begin uvm_severity a0; uvm_action a1; h.set_report_severity_action(a0, a1); end
    begin string a0; uvm_action a1; h.set_report_id_action(a0, a1); end
    begin uvm_severity a0; string a1; uvm_action a2; h.set_report_severity_id_action(a0, a1, a2); end
    begin uvm_severity a0; string a1; void'(h.get_report_file_handle(a0, a1)); end
    begin UVM_FILE a0; h.set_report_default_file(a0); end
    begin string a0; UVM_FILE a1; h.set_report_id_file(a0, a1); end
    begin uvm_severity a0; UVM_FILE a1; h.set_report_severity_file(a0, a1); end
    begin uvm_severity a0; string a1; UVM_FILE a2; h.set_report_severity_id_file(a0, a1, a2); end
    begin uvm_severity a0; uvm_severity a1; h.set_report_severity_override(a0, a1); end
    begin uvm_severity a0; string a1; uvm_severity a2; h.set_report_severity_id_override(a0, a1, a2); end
    begin uvm_report_handler a0; h.set_report_handler(a0); end
    begin  void'(h.get_report_handler()); end
    begin  h.reset_report_handler(); end
    begin UVM_FILE a0; h.report_header(a0); end
    begin  h.die(); end
    begin UVM_FILE a0; h.report_summarize(a0); end
    begin int a0; h.set_report_max_quit_count(a0); end
    begin  h.dump_report_state(); end
    begin string a0; string a1; int a2; string a3; int a4; void'(h.report_info_hook(a0, a1, a2, a3, a4)); end
    begin string a0; string a1; int a2; string a3; int a4; void'(h.report_error_hook(a0, a1, a2, a3, a4)); end
    begin string a0; string a1; int a2; string a3; int a4; void'(h.report_warning_hook(a0, a1, a2, a3, a4)); end
    begin string a0; string a1; int a2; string a3; int a4; void'(h.report_fatal_hook(a0, a1, a2, a3, a4)); end
    begin string a0; string a1; int a2; string a3; int a4; void'(h.report_hook(a0, a1, a2, a3, a4)); end
    begin  void'(h.get_report_server()); end
endtask
task automatic uvm_anchor_api_uvm_phase(uvm_phase h);
    begin  void'(h.get_phase_type()); end
    begin int a0; h.set_max_ready_to_end_iterations(a0); end
    begin  void'(h.get_max_ready_to_end_iterations()); end
    begin int a0; h.set_default_max_ready_to_end_iterations(a0); end
    begin  void'(h.get_default_max_ready_to_end_iterations()); end
    begin uvm_phase_state a0; h.set_state(a0); end
    begin  void'(h.get_state()); end
    begin  void'(h.get_run_count()); end
    begin string a0; bit a1; void'(h.find_by_name(a0, a1)); end
    begin uvm_phase a0; bit a1; void'(h.find(a0, a1)); end
    begin uvm_phase a0; void'(h.is(a0)); end
    begin uvm_phase a0; void'(h.is_before(a0)); end
    begin uvm_phase a0; void'(h.is_after(a0)); end
    begin uvm_component a0; uvm_phase a1; h.exec_func(a0, a1); end
    begin uvm_component a0; uvm_phase a1; h.exec_task(a0, a1); end
    begin uvm_phase a0; uvm_phase a1; uvm_phase a2; uvm_phase a3; uvm_phase a4; uvm_phase a5; h.add(a0, a1, a2, a3, a4, a5); end
    begin  void'(h.get_parent()); end
    begin  void'(h.get_full_name()); end
    begin bit a0; void'(h.get_schedule(a0)); end
    begin bit a0; void'(h.get_schedule_name(a0)); end
    begin  void'(h.get_domain()); end
    begin  void'(h.get_imp()); end
    begin  void'(h.get_domain_name()); end
    begin uvm_phase a0[]; h.get_adjacent_predecessor_nodes(a0); end
    begin uvm_phase a0[]; h.get_adjacent_successor_nodes(a0); end
    begin uvm_object a0; string a1; int a2; h.raise_objection(a0, a1, a2); end
    begin uvm_object a0; string a1; int a2; h.drop_objection(a0, a1, a2); end
    begin uvm_object a0; void'(h.get_objection_count(a0)); end
    begin uvm_object a0; void'(h.get_objection_total(a0)); end
    begin uvm_domain a0; uvm_phase a1; uvm_phase a2; h.sync(a0, a1, a2); end
    begin uvm_domain a0; uvm_phase a1; uvm_phase a2; h.unsync(a0, a1, a2); end
    begin uvm_phase_state a0; uvm_wait_op a1; h.wait_for_state(a0, a1); end
    begin uvm_phase a0; h.jump(a0); end
    begin  void'(h.is_jumping_forward()); end
    begin  void'(h.is_jumping_backward()); end
    begin  void'(h.is_ending_prematurely()); end
    begin uvm_phase a0; h.jump_all(a0); end
    begin  void'(h.get_jump_target()); end
    begin uvm_component a0; uvm_phase a1; uvm_phase_state a2; h.traverse(a0, a1, a2); end
    begin uvm_component a0; uvm_phase a1; h.execute(a0, a1); end
    begin  void'(h.get_begin_node()); end
    begin  void'(h.get_end_node()); end
    begin uvm_phase::edges_t a0; h.get_predecessors(a0); end
    begin uvm_phase::edges_t a0; h.get_successors(a0); end
    begin uvm_phase::edges_t a0; h.get_sync_relationships(a0); end
    begin uvm_phase_state a0; h.clear(a0); end
    begin uvm_phase_state a0; uvm_phase a1; h.clear_successors(a0, a1); end
    begin  h.wait_for_self_and_siblings_to_drop(); end
    begin  h.kill(); end
    begin  h.kill_successors(); end
    begin  void'(h.convert2string()); end
    begin  void'(h.is_domain()); end
    begin  void'(h.get_objection()); end
endtask
task automatic uvm_anchor_api_uvm_objection(uvm_objection h);
    begin int a0; void'(h.trace_mode(a0)); end
    begin bit a0; h.set_propagate_mode(a0); end
    begin  void'(h.get_propagate_mode()); end
    begin uvm_object a0; string a1; int a2; h.raise_objection(a0, a1, a2); end
    begin uvm_object a0; string a1; int a2; h.drop_objection(a0, a1, a2); end
    begin uvm_object a0; h.clear(a0); end
    begin uvm_object a0; time a1; h.set_drain_time(a0, a1); end
    begin uvm_object a0; uvm_object a1; string a2; int a3; h.raised(a0, a1, a2, a3); end
    begin uvm_object a0; uvm_object a1; string a2; int a3; h.dropped(a0, a1, a2, a3); end
    begin uvm_object a0; uvm_object a1; string a2; int a3; h.all_dropped(a0, a1, a2, a3); end
    begin uvm_object a0[$]; h.get_objectors(a0); end
    begin uvm_objection_event a0; uvm_object a1; h.wait_for(a0, a1); end
    begin uvm_object a0; int a1; h.wait_for_total_count(a0, a1); end
    begin uvm_object a0; void'(h.get_objection_count(a0)); end
    begin uvm_object a0; void'(h.get_objection_total(a0)); end
    begin uvm_object a0; void'(h.get_drain_time(a0)); end
    begin  void'(h.convert2string()); end
    begin uvm_object a0; bit a1; h.display_objections(a0, a1); end
    begin string a0; void'(h.create(a0)); end
    begin uvm_object a0; h.do_copy(a0); end
endtask
task automatic uvm_anchor_api_uvm_root(uvm_root h);
    begin  void'(h.get()); end
    begin string a0; h.run_test(a0); end
    begin  h.die(); end
    begin time a0; bit a1; h.set_timeout(a0, a1); end
    begin  void'(h.get_finish_on_completion()); end
    begin bit a0; h.set_finish_on_completion(a0); end
    begin string a0; void'(h.find(a0)); end
    begin string a0; uvm_component a1[$]; uvm_component a2; h.find_all(a0, a1, a2); end
    begin uvm_printer a0; h.print_topology(a0); end
    begin bit a0; h.set_enable_print_topology(a0); end
    begin  void'(h.get_enable_print_topology()); end
    begin uvm_phase a0; h.build_phase(a0); end
    begin UVM_FILE a0; h.report_header(a0); end
    begin uvm_phase a0; h.run_phase(a0); end
    begin uvm_phase a0; h.phase_started(a0); end
    begin uvm_phase a0; h.end_of_elaboration_phase(a0); end
endtask
task automatic uvm_anchor_api_uvm_factory(uvm_factory h);
    begin  void'(h.get()); end
    begin uvm_factory a0; h.set(a0); end
    begin uvm_object_wrapper a0; h.register(a0); end
    begin uvm_object_wrapper a0; uvm_object_wrapper a1; string a2; h.set_inst_override_by_type(a0, a1, a2); end
    begin string a0; string a1; string a2; h.set_inst_override_by_name(a0, a1, a2); end
    begin uvm_object_wrapper a0; uvm_object_wrapper a1; bit a2; h.set_type_override_by_type(a0, a1, a2); end
    begin string a0; string a1; bit a2; h.set_type_override_by_name(a0, a1, a2); end
    begin uvm_object_wrapper a0; string a1; string a2; void'(h.create_object_by_type(a0, a1, a2)); end
    begin uvm_object_wrapper a0; string a1; string a2; uvm_component a3; void'(h.create_component_by_type(a0, a1, a2, a3)); end
    begin string a0; string a1; string a2; void'(h.create_object_by_name(a0, a1, a2)); end
    begin string a0; void'(h.is_type_name_registered(a0)); end
    begin uvm_object_wrapper a0; void'(h.is_type_registered(a0)); end
    begin string a0; string a1; string a2; uvm_component a3; void'(h.create_component_by_name(a0, a1, a2, a3)); end
    begin string a0; uvm_object_wrapper a1; h.set_type_alias(a0, a1); end
    begin string a0; uvm_object_wrapper a1; string a2; h.set_inst_alias(a0, a1, a2); end
    begin uvm_object_wrapper a0; string a1; string a2; h.debug_create_by_type(a0, a1, a2); end
    begin string a0; string a1; string a2; h.debug_create_by_name(a0, a1, a2); end
    begin uvm_object_wrapper a0; string a1; void'(h.find_override_by_type(a0, a1)); end
    begin string a0; string a1; void'(h.find_override_by_name(a0, a1)); end
    begin string a0; void'(h.find_wrapper_by_name(a0)); end
    begin int a0; h.print(a0); end
endtask
task automatic uvm_anchor_api_uvm_report_catcher(uvm_report_catcher h);
    begin  void'(h.get_client()); end
    begin  void'(h.get_severity()); end
    begin  void'(h.get_context()); end
    begin  void'(h.get_verbosity()); end
    begin  void'(h.get_id()); end
    begin  void'(h.get_message()); end
    begin  void'(h.get_action()); end
    begin  void'(h.get_fname()); end
    begin  void'(h.get_line()); end
    begin  void'(h.get_element_container()); end
    begin UVM_FILE a0; h.print_catcher(a0); end
    begin int a0; h.debug_report_catcher(a0); end
    begin  void'(h.catch()); end
    begin uvm_report_message a0; void'(h.process_all_report_catchers(a0)); end
    begin UVM_FILE a0; h.summarize(a0); end
    begin string a0; void'(h.get_report_catcher(a0)); end
endtask
task automatic uvm_anchor_api_uvm_report_server(uvm_report_server h);
    begin int a0; bit a1; h.set_max_quit_count(a0, a1); end
    begin  void'(h.get_max_quit_count()); end
    begin int a0; h.set_quit_count(a0); end
    begin  void'(h.get_quit_count()); end
    begin uvm_severity a0; int a1; h.set_severity_count(a0, a1); end
    begin uvm_severity a0; void'(h.get_severity_count(a0)); end
    begin string a0; int a1; h.set_id_count(a0, a1); end
    begin string a0; void'(h.get_id_count(a0)); end
    begin string a0[$]; h.get_id_set(a0); end
    begin uvm_severity a0[$]; h.get_severity_set(a0); end
    begin uvm_tr_database a0; h.set_message_database(a0); end
    begin  void'(h.get_message_database()); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_report_message a0; h.process_report_message(a0); end
    begin uvm_report_message a0; string a1; h.execute_report_message(a0, a1); end
    begin uvm_report_message a0; string a1; void'(h.compose_report_message(a0, a1)); end
    begin UVM_FILE a0; h.report_summarize(a0); end
    begin uvm_report_server a0; h.set_server(a0); end
    begin  void'(h.get_server()); end
    begin  h.dump_server_state(); end
endtask
task automatic uvm_anchor_api_uvm_report_message(uvm_report_message h);
    begin string a0; void'(h.new_report_message(a0)); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_object a0; h.do_copy(a0); end
    begin  void'(h.get_report_object()); end
    begin uvm_report_object a0; h.set_report_object(a0); end
    begin  void'(h.get_report_handler()); end
    begin uvm_report_handler a0; h.set_report_handler(a0); end
    begin  void'(h.get_report_server()); end
    begin uvm_report_server a0; h.set_report_server(a0); end
    begin  void'(h.get_severity()); end
    begin uvm_severity a0; h.set_severity(a0); end
    begin  void'(h.get_id()); end
    begin string a0; h.set_id(a0); end
    begin  void'(h.get_message()); end
    begin string a0; h.set_message(a0); end
    begin  void'(h.get_verbosity()); end
    begin int a0; h.set_verbosity(a0); end
    begin  void'(h.get_filename()); end
    begin string a0; h.set_filename(a0); end
    begin  void'(h.get_line()); end
    begin int a0; h.set_line(a0); end
    begin  void'(h.get_context()); end
    begin string a0; h.set_context(a0); end
    begin  void'(h.get_action()); end
    begin uvm_action a0; h.set_action(a0); end
    begin  void'(h.get_file()); end
    begin UVM_FILE a0; h.set_file(a0); end
    begin  void'(h.get_element_container()); end
    begin uvm_severity a0; string a1; string a2; int a3; string a4; int a5; string a6; h.set_report_message(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_recorder a0; h.do_record(a0); end
    begin string a0; uvm_bitstream_t a1; int a2; uvm_radix_enum a3; uvm_action a4; h.add_int(a0, a1, a2, a3, a4); end
    begin string a0; string a1; uvm_action a2; h.add_string(a0, a1, a2); end
    begin string a0; uvm_object a1; uvm_action a2; h.add_object(a0, a1, a2); end
endtask
task automatic uvm_anchor_api_uvm_cmdline_processor(uvm_cmdline_processor h);
    begin  void'(h.get_inst()); end
    begin string a0[$]; h.get_args(a0); end
    begin string a0[$]; h.get_plusargs(a0); end
    begin string a0[$]; h.get_uvm_args(a0); end
    begin string a0; string a1[$]; void'(h.get_arg_matches(a0, a1)); end
    begin string a0; string a1; void'(h.get_arg_value(a0, a1)); end
    begin string a0; string a1[$]; void'(h.get_arg_values(a0, a1)); end
    begin  void'(h.get_tool_name()); end
    begin  void'(h.get_tool_version()); end
endtask
task automatic uvm_anchor_api_uvm_event_base(uvm_event_base h);
    begin bit a0; h.wait_on(a0); end
    begin bit a0; h.wait_off(a0); end
    begin  h.wait_trigger(); end
    begin  h.wait_ptrigger(); end
    begin  void'(h.get_trigger_time()); end
    begin  void'(h.is_on()); end
    begin  void'(h.is_off()); end
    begin bit a0; h.reset(a0); end
    begin  h.cancel(); end
    begin  void'(h.get_num_waiters()); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_object a0; h.do_copy(a0); end
endtask
task automatic uvm_anchor_api_uvm_barrier(uvm_barrier h);
    begin  h.wait_for(); end
    begin bit a0; h.reset(a0); end
    begin bit a0; h.set_auto_reset(a0); end
    begin int a0; h.set_threshold(a0); end
    begin  void'(h.get_threshold()); end
    begin  void'(h.get_num_waiters()); end
    begin  h.cancel(); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_object a0; h.do_copy(a0); end
endtask
task automatic uvm_anchor_api_uvm_transaction(uvm_transaction h);
    begin time a0; h.accept_tr(a0); end
    begin time a0; uvm_tr_handle_t a1; void'(h.begin_tr(a0, a1)); end
    begin time a0; uvm_tr_handle_t a1; void'(h.begin_child_tr(a0, a1)); end
    begin time a0; bit a1; h.end_tr(a0, a1); end
    begin  void'(h.get_tr_handle()); end
    begin  h.disable_recording(); end
    begin uvm_tr_stream a0; h.enable_recording(a0); end
    begin  void'(h.is_recording_enabled()); end
    begin  void'(h.is_active()); end
    begin  void'(h.get_event_pool()); end
    begin uvm_component a0; h.set_initiator(a0); end
    begin  void'(h.get_initiator()); end
    begin  void'(h.get_accept_time()); end
    begin  void'(h.get_begin_time()); end
    begin  void'(h.get_end_time()); end
    begin uvm_transaction_id_t a0; h.set_transaction_id(a0); end
    begin  void'(h.get_transaction_id()); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_recorder a0; h.do_record(a0); end
    begin uvm_object a0; h.do_copy(a0); end
endtask
task automatic uvm_anchor_api_uvm_domain(uvm_domain h);
    begin uvm_domain a0[string]; h.get_domains(a0); end
    begin  void'(h.get_uvm_schedule()); end
    begin  void'(h.get_common_domain()); end
    begin uvm_phase a0; h.add_uvm_phases(a0); end
    begin  void'(h.get_uvm_domain()); end
    begin uvm_phase a0; h.jump(a0); end
    begin uvm_phase a0; h.jump_all(a0); end
endtask
task automatic uvm_anchor_api_uvm_comparer(uvm_comparer h);
    begin  h.flush(); end
    begin uvm_object a0; uvm_object a1; uvm_recursion_policy_enum a2; bit a3; void'(h.object_compared(a0, a1, a2, a3)); end
    begin  void'(h.get_miscompares()); end
    begin  void'(h.get_result()); end
    begin uvm_recursion_policy_enum a0; h.set_recursion_policy(a0); end
    begin  void'(h.get_recursion_policy()); end
    begin bit a0; h.set_check_type(a0); end
    begin  void'(h.get_check_type()); end
    begin int unsigned a0; h.set_show_max(a0); end
    begin  void'(h.get_show_max()); end
    begin int unsigned a0; h.set_verbosity(a0); end
    begin  void'(h.get_verbosity()); end
    begin uvm_severity a0; h.set_severity(a0); end
    begin  void'(h.get_severity()); end
    begin int unsigned a0; h.set_threshold(a0); end
    begin  void'(h.get_threshold()); end
    begin string a0; uvm_bitstream_t a1; uvm_bitstream_t a2; int a3; uvm_radix_enum a4; void'(h.compare_field(a0, a1, a2, a3, a4)); end
    begin string a0; uvm_integral_t a1; uvm_integral_t a2; int a3; uvm_radix_enum a4; void'(h.compare_field_int(a0, a1, a2, a3, a4)); end
    begin string a0; real a1; real a2; void'(h.compare_field_real(a0, a1, a2)); end
    begin string a0; uvm_object a1; uvm_object a2; void'(h.compare_object(a0, a1, a2)); end
    begin string a0; string a1; string a2; void'(h.compare_string(a0, a1, a2)); end
    begin string a0; h.print_msg(a0); end
    begin uvm_object a0; uvm_object a1; h.print_msg_object(a0, a1); end
endtask
task automatic uvm_anchor_api_uvm_printer(uvm_printer h);
    begin string a0; uvm_bitstream_t a1; int a2; uvm_radix_enum a3; byte a4; string a5; h.print_field(a0, a1, a2, a3, a4, a5); end
    begin string a0; uvm_bitstream_t a1; int a2; uvm_radix_enum a3; byte a4; string a5; h.print_int(a0, a1, a2, a3, a4, a5); end
    begin string a0; uvm_integral_t a1; int a2; uvm_radix_enum a3; byte a4; string a5; h.print_field_int(a0, a1, a2, a3, a4, a5); end
    begin string a0; uvm_object a1; byte a2; h.print_object(a0, a1, a2); end
    begin string a0; uvm_object a1; byte a2; h.print_object_header(a0, a1, a2); end
    begin string a0; string a1; byte a2; h.print_string(a0, a1, a2); end
    begin uvm_object a0; uvm_recursion_policy_enum a1; void'(h.object_printed(a0, a1)); end
    begin string a0; time a1; byte a2; h.print_time(a0, a1, a2); end
    begin string a0; real a1; byte a2; h.print_real(a0, a1, a2); end
    begin string a0; string a1; int a2; string a3; byte a4; h.print_generic(a0, a1, a2, a3, a4); end
    begin string a0; string a1; string a2; string a3; h.print_generic_element(a0, a1, a2, a3); end
    begin  void'(h.emit()); end
    begin  h.flush(); end
    begin bit a0; h.set_name_enabled(a0); end
    begin  void'(h.get_name_enabled()); end
    begin bit a0; h.set_type_name_enabled(a0); end
    begin  void'(h.get_type_name_enabled()); end
    begin bit a0; h.set_size_enabled(a0); end
    begin  void'(h.get_size_enabled()); end
    begin bit a0; h.set_id_enabled(a0); end
    begin  void'(h.get_id_enabled()); end
    begin bit a0; h.set_radix_enabled(a0); end
    begin  void'(h.get_radix_enabled()); end
    begin uvm_radix_enum a0; string a1; h.set_radix_string(a0, a1); end
    begin uvm_radix_enum a0; void'(h.get_radix_string(a0)); end
    begin uvm_radix_enum a0; h.set_default_radix(a0); end
    begin  void'(h.get_default_radix()); end
    begin bit a0; h.set_root_enabled(a0); end
    begin  void'(h.get_root_enabled()); end
    begin uvm_recursion_policy_enum a0; h.set_recursion_policy(a0); end
    begin  void'(h.get_recursion_policy()); end
    begin int a0; h.set_max_depth(a0); end
    begin  void'(h.get_max_depth()); end
    begin UVM_FILE a0; h.set_file(a0); end
    begin  void'(h.get_file()); end
    begin string a0; h.set_line_prefix(a0); end
    begin  void'(h.get_line_prefix()); end
    begin int a0; h.set_begin_elements(a0); end
    begin  void'(h.get_begin_elements()); end
    begin int a0; h.set_end_elements(a0); end
    begin  void'(h.get_end_elements()); end
    begin string a0; string a1; string a2; string a3; h.push_element(a0, a1, a2, a3); end
    begin  h.pop_element(); end
    begin string a0; int a1; string a2; byte a3; h.print_array_header(a0, a1, a2, a3); end
    begin int a0; int a1; h.print_array_range(a0, a1); end
    begin int a0; h.print_array_footer(a0); end
    begin uvm_printer_row_info a0; void'(h.format_row(a0)); end
    begin  void'(h.format_header()); end
    begin  void'(h.format_footer()); end
    begin  void'(h.istop()); end
    begin int a0; string a1; void'(h.index_string(a0, a1)); end
    begin uvm_radix_enum a0; void'(h.get_radix_str(a0)); end
endtask
task automatic uvm_anchor_api_uvm_packer(uvm_packer h);
    begin bit unsigned a0[]; h.set_packed_bits(a0); end
    begin byte unsigned a0[]; h.set_packed_bytes(a0); end
    begin int unsigned a0[]; h.set_packed_ints(a0); end
    begin longint unsigned a0[]; h.set_packed_longints(a0); end
    begin bit unsigned a0[]; h.get_packed_bits(a0); end
    begin byte unsigned a0[]; h.get_packed_bytes(a0); end
    begin int unsigned a0[]; h.get_packed_ints(a0); end
    begin longint unsigned a0[]; h.get_packed_longints(a0); end
    begin  h.flush(); end
    begin uvm_bitstream_t a0; int a1; h.pack_field(a0, a1); end
    begin uvm_integral_t a0; int a1; h.pack_field_int(a0, a1); end
    begin bit a0[]; int a1; h.pack_bits(a0, a1); end
    begin byte a0[]; int a1; h.pack_bytes(a0, a1); end
    begin int a0[]; int a1; h.pack_ints(a0, a1); end
    begin string a0; h.pack_string(a0); end
    begin time a0; h.pack_time(a0); end
    begin real a0; h.pack_real(a0); end
    begin uvm_object a0; h.pack_object(a0); end
    begin uvm_object a0; h.pack_object_with_meta(a0); end
    begin uvm_object_wrapper a0; h.pack_object_wrapper(a0); end
    begin  void'(h.is_null()); end
    begin  void'(h.is_object_wrapper()); end
    begin int a0; void'(h.unpack_field(a0)); end
    begin int a0; void'(h.unpack_field_int(a0)); end
    begin bit a0[]; int a1; h.unpack_bits(a0, a1); end
    begin byte a0[]; int a1; h.unpack_bytes(a0, a1); end
    begin int a0[]; int a1; h.unpack_ints(a0, a1); end
    begin  void'(h.unpack_string()); end
    begin  void'(h.unpack_time()); end
    begin  void'(h.unpack_real()); end
    begin uvm_object a0; h.unpack_object(a0); end
    begin uvm_object a0; h.unpack_object_with_meta(a0); end
    begin  void'(h.unpack_object_wrapper()); end
    begin  void'(h.get_packed_size()); end
    begin int a0; string a1; int a2; h.index_error(a0, a1, a2); end
    begin int a0; string a1; void'(h.enough_bits(a0, a1)); end
    begin int a0; void'(h.unpack_string_with_size(a0)); end
endtask
task automatic uvm_anchor_api_uvm_recorder(uvm_recorder h);
    begin uvm_recursion_policy_enum a0; h.set_recursion_policy(a0); end
    begin  void'(h.get_recursion_policy()); end
    begin bit a0; h.set_id_enabled(a0); end
    begin  void'(h.get_id_enabled()); end
    begin uvm_radix_enum a0; h.set_default_radix(a0); end
    begin  void'(h.get_default_radix()); end
    begin  h.flush(); end
    begin  void'(h.get_stream()); end
    begin time a0; h.close(a0); end
    begin time a0; h.free(a0); end
    begin  void'(h.is_open()); end
    begin  void'(h.get_open_time()); end
    begin  void'(h.is_closed()); end
    begin  void'(h.get_close_time()); end
    begin  void'(h.get_handle()); end
    begin int a0; void'(h.get_recorder_from_handle(a0)); end
    begin string a0; uvm_bitstream_t a1; int a2; uvm_radix_enum a3; h.record_field(a0, a1, a2, a3); end
    begin string a0; uvm_integral_t a1; int a2; uvm_radix_enum a3; h.record_field_int(a0, a1, a2, a3); end
    begin string a0; real a1; h.record_field_real(a0, a1); end
    begin string a0; uvm_object a1; h.record_object(a0, a1); end
    begin string a0; string a1; h.record_string(a0, a1); end
    begin string a0; time a1; h.record_time(a0, a1); end
    begin string a0; string a1; string a2; h.record_generic(a0, a1, a2); end
    begin  void'(h.use_record_attribute()); end
    begin  void'(h.get_record_attribute_handle()); end
    begin uvm_object a0; uvm_recursion_policy_enum a1; void'(h.object_recorded(a0, a1)); end
    begin  void'(h.open_file()); end
    begin string a0; string a1; string a2; void'(h.create_stream(a0, a1, a2)); end
    begin int a0; string a1; logic [1023:0] a2; uvm_radix_enum a3; int a4; h.set_attribute(a0, a1, a2, a3, a4); end
    begin string a0; int a1; void'(h.check_handle_kind(a0, a1)); end
    begin string a0; int a1; string a2; string a3; string a4; time a5; void'(h.begin_tr(a0, a1, a2, a3, a4, a5)); end
    begin int a0; time a1; h.end_tr(a0, a1); end
    begin int a0; int a1; string a2; h.link_tr(a0, a1, a2); end
    begin int a0; h.free_tr(a0); end
endtask
task automatic uvm_anchor_api_uvm_coreservice_t(uvm_coreservice_t h);
    begin  void'(h.get_factory()); end
    begin uvm_factory a0; h.set_factory(a0); end
    begin  void'(h.get_report_server()); end
    begin uvm_report_server a0; h.set_report_server(a0); end
    begin  void'(h.get_default_tr_database()); end
    begin uvm_tr_database a0; h.set_default_tr_database(a0); end
    begin uvm_visitor#(uvm_component) a0; h.set_component_visitor(a0); end
    begin  void'(h.get_component_visitor()); end
    begin  void'(h.get_root()); end
    begin int a0; h.set_phase_max_ready_to_end(a0); end
    begin  void'(h.get_phase_max_ready_to_end()); end
    begin uvm_printer a0; h.set_default_printer(a0); end
    begin  void'(h.get_default_printer()); end
    begin uvm_packer a0; h.set_default_packer(a0); end
    begin  void'(h.get_default_packer()); end
    begin uvm_comparer a0; h.set_default_comparer(a0); end
    begin  void'(h.get_default_comparer()); end
    begin  void'(h.get_global_seed()); end
    begin uvm_copier a0; h.set_default_copier(a0); end
    begin  void'(h.get_default_copier()); end
    begin  void'(h.get_uvm_seeding()); end
    begin bit a0; h.set_uvm_seeding(a0); end
    begin uvm_resource_pool a0; h.set_resource_pool(a0); end
    begin  void'(h.get_resource_pool()); end
    begin int unsigned a0; h.set_resource_pool_default_precedence(a0); end
    begin  void'(h.get_resource_pool_default_precedence()); end
    begin  void'(h.get_phase_hopper()); end
    begin  void'(h.get()); end
    begin uvm_coreservice_t a0; h.set(a0); end
endtask
task automatic uvm_anchor_api_uvm_sequence_item(uvm_sequence_item h);
    begin int a0; h.set_sequence_id(a0); end
    begin  void'(h.get_sequence_id()); end
    begin uvm_sequence_base a0; uvm_sequencer_base a1; h.set_item_context(a0, a1); end
    begin bit a0; h.set_use_sequence_info(a0); end
    begin  void'(h.get_use_sequence_info()); end
    begin uvm_sequence_item a0; h.set_id_info(a0); end
    begin uvm_sequencer_base a0; h.set_sequencer(a0); end
    begin  void'(h.get_sequencer()); end
    begin uvm_sequence_base a0; h.set_parent_sequence(a0); end
    begin  void'(h.get_parent_sequence()); end
    begin int a0; h.set_depth(a0); end
    begin  void'(h.get_depth()); end
    begin  void'(h.is_item()); end
    begin  void'(h.get_full_name()); end
    begin  void'(h.get_root_sequence_name()); end
    begin  void'(h.get_root_sequence()); end
    begin  void'(h.get_sequence_path()); end
    begin  void'(h.uvm_get_report_object()); end
    begin int a0; uvm_severity a1; string a2; void'(h.uvm_report_enabled(a0, a1, a2)); end
    begin uvm_severity a0; string a1; string a2; int a3; string a4; int a5; string a6; bit a7; h.uvm_report(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin string a0; string a1; int a2; string a3; int a4; string a5; bit a6; h.uvm_report_info(a0, a1, a2, a3, a4, a5, a6); end
    begin string a0; string a1; int a2; string a3; int a4; string a5; bit a6; h.uvm_report_warning(a0, a1, a2, a3, a4, a5, a6); end
    begin string a0; string a1; int a2; string a3; int a4; string a5; bit a6; h.uvm_report_error(a0, a1, a2, a3, a4, a5, a6); end
    begin string a0; string a1; int a2; string a3; int a4; string a5; bit a6; h.uvm_report_fatal(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_report_message a0; h.uvm_process_report_message(a0); end
    begin uvm_printer a0; h.do_print(a0); end
endtask
task automatic uvm_anchor_api_uvm_sequence_base(uvm_sequence_base h);
    begin  void'(h.get_randomize_enabled()); end
    begin bit a0; h.set_randomize_enabled(a0); end
    begin  void'(h.is_item()); end
    begin  void'(h.get_sequence_state()); end
    begin int unsigned a0; h.wait_for_sequence_state(a0); end
    begin  void'(h.get_tr_handle()); end
    begin uvm_sequencer_base a0; uvm_sequence_base a1; int a2; bit a3; h.start(a0, a1, a2, a3); end
    begin  h.clean_exit_sequence(); end
    begin  h.pre_start(); end
    begin  h.pre_body(); end
    begin bit a0; h.pre_do(a0); end
    begin uvm_sequence_item a0; h.mid_do(a0); end
    begin  h.body(); end
    begin uvm_sequence_item a0; h.post_do(a0); end
    begin  h.post_body(); end
    begin  h.post_start(); end
    begin  void'(h.get_starting_phase()); end
    begin uvm_phase a0; h.set_starting_phase(a0); end
    begin bit a0; h.set_automatic_phase_objection(a0); end
    begin  void'(h.get_automatic_phase_objection()); end
    begin int a0; h.set_priority(a0); end
    begin  void'(h.get_priority()); end
    begin  void'(h.is_relevant()); end
    begin  h.wait_for_relevant(); end
    begin uvm_sequencer_base a0; h.lock(a0); end
    begin uvm_sequencer_base a0; h.grab(a0); end
    begin uvm_sequencer_base a0; h.unlock(a0); end
    begin uvm_sequencer_base a0; h.ungrab(a0); end
    begin  void'(h.is_blocked()); end
    begin  void'(h.has_lock()); end
    begin  h.kill(); end
    begin  h.do_kill(); end
    begin uvm_sequence_item a0; int a1; uvm_sequencer_base a2; h.start_item(a0, a1, a2); end
    begin uvm_sequence_item a0; int a1; h.finish_item(a0, a1); end
    begin int a0; bit a1; h.wait_for_grant(a0, a1); end
    begin uvm_sequence_item a0; bit a1; h.send_request(a0, a1); end
    begin int a0; h.wait_for_item_done(a0); end
    begin bit a0; h.use_response_handler(a0); end
    begin  void'(h.get_use_response_handler()); end
    begin uvm_sequence_item a0; h.response_handler(a0); end
    begin bit a0; h.set_response_queue_error_report_enabled(a0); end
    begin bit a0; h.set_response_queue_error_report_disabled(a0); end
    begin  void'(h.get_response_queue_error_report_enabled()); end
    begin  void'(h.get_response_queue_error_report_disabled()); end
    begin int a0; h.set_response_queue_depth(a0); end
    begin  void'(h.get_response_queue_depth()); end
    begin  h.clear_response_queue(); end
    begin uvm_sequence_item a0; h.put_base_response(a0); end
    begin uvm_sequence_item a0; h.put_response(a0); end
    begin uvm_sequence_item a0; int a1; h.get_base_response(a0, a1); end
endtask
task automatic uvm_anchor_api_uvm_sequencer_base(uvm_sequencer_base h);
    begin uvm_phase a0; h.build_phase(a0); end
    begin uvm_sequence_base a0; uvm_sequence_base a1; void'(h.is_child(a0, a1)); end
    begin int a0[$]; void'(h.user_priority_arbitration(a0)); end
    begin uvm_sequence_item a0; h.execute_item(a0); end
    begin uvm_phase a0; h.start_phase_sequence(a0); end
    begin uvm_phase a0; h.stop_phase_sequence(a0); end
    begin uvm_sequence_base a0; int a1; bit a2; h.wait_for_grant(a0, a1, a2); end
    begin uvm_sequence_base a0; int a1; h.wait_for_item_done(a0, a1); end
    begin uvm_sequence_base a0; void'(h.is_blocked(a0)); end
    begin uvm_sequence_base a0; void'(h.has_lock(a0)); end
    begin uvm_sequence_base a0; h.lock(a0); end
    begin uvm_sequence_base a0; h.grab(a0); end
    begin uvm_sequence_base a0; h.unlock(a0); end
    begin uvm_sequence_base a0; h.ungrab(a0); end
    begin  h.stop_sequences(); end
    begin  void'(h.is_grabbed()); end
    begin  void'(h.current_grabber()); end
    begin  void'(h.has_do_available()); end
    begin uvm_sequencer_arb_mode a0; h.set_arbitration(a0); end
    begin  void'(h.get_arbitration()); end
    begin  h.wait_for_sequences(); end
    begin uvm_sequence_base a0; uvm_sequence_item a1; bit a2; h.send_request(a0, a1, a2); end
    begin int a0; void'(h.get_arbitration_sequence(a0)); end
    begin uvm_sequence_base a0; h.kill_sequence(a0); end
    begin uvm_sequence_item a0; h.analysis_write(a0); end
    begin uvm_printer a0; h.do_print(a0); end
    begin  void'(h.convert2string()); end
    begin  h.disable_auto_item_recording(); end
    begin  void'(h.is_auto_item_recording_enabled()); end
endtask
task automatic uvm_anchor_api_uvm_sequence_library(uvm_sequence_library#(uvm_sequence_item) h);
    begin int unsigned a0; void'(h.select_sequence(a0)); end
    begin uvm_object_wrapper a0; h.add_typewide_sequence(a0); end
    begin uvm_object_wrapper a0[$]; h.add_typewide_sequences(a0); end
    begin uvm_object_wrapper a0; h.add_sequence(a0); end
    begin uvm_object_wrapper a0[$]; h.add_sequences(a0); end
    begin uvm_object_wrapper a0; h.remove_sequence(a0); end
    begin uvm_object_wrapper a0[$]; h.get_sequences(a0); end
    begin int unsigned a0; void'(h.get_sequence(a0)); end
    begin  h.init_sequence_library(); end
    begin uvm_object_wrapper a0; h.execute(a0); end
    begin  h.body(); end
    begin uvm_printer a0; h.do_print(a0); end
endtask
task automatic uvm_anchor_api_uvm_agent(uvm_agent h);
    begin uvm_phase a0; h.build_phase(a0); end
    begin  void'(h.get_is_active()); end
endtask
task automatic uvm_anchor_api_uvm_policy(uvm_policy h);
    begin  h.flush(); end
    begin uvm_object_wrapper a0; void'(h.extension_exists(a0)); end
    begin uvm_object a0; void'(h.set_extension(a0)); end
    begin uvm_object_wrapper a0; void'(h.get_extension(a0)); end
    begin uvm_object_wrapper a0; h.clear_extension(a0); end
    begin  h.clear_extensions(); end
    begin uvm_object a0; h.push_active_object(a0); end
    begin  void'(h.pop_active_object()); end
    begin  void'(h.get_active_object()); end
    begin  void'(h.get_active_object_depth()); end
endtask
task automatic uvm_anchor_api_uvm_copier(uvm_copier h);
    begin uvm_object a0; uvm_object a1; h.copy_object(a0, a1); end
    begin uvm_object a0; uvm_object a1; uvm_recursion_policy_enum a2; void'(h.object_copied(a0, a1, a2)); end
    begin  h.flush(); end
    begin uvm_recursion_policy_enum a0; h.set_recursion_policy(a0); end
    begin  void'(h.get_recursion_policy()); end
    begin uvm_object a0; void'(h.get_num_copies(a0)); end
endtask
task automatic uvm_anchor_api_uvm_heartbeat(uvm_heartbeat h);
    begin uvm_heartbeat_modes a0; void'(h.set_mode(a0)); end
    begin uvm_event#(uvm_object) a0; uvm_component a1[$]; h.set_heartbeat(a0, a1); end
    begin uvm_component a0; h.add(a0); end
    begin uvm_component a0; h.remove(a0); end
    begin uvm_event#(uvm_object) a0; h.start(a0); end
    begin  h.stop(); end
endtask
task automatic uvm_anchor_api_uvm_report_handler(uvm_report_handler h);
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_report_message a0; h.process_report_message(a0); end
    begin uvm_action a0; void'(h.format_action(a0)); end
    begin  h.initialize(); end
    begin int a0; h.set_verbosity_level(a0); end
    begin uvm_severity a0; string a1; void'(h.get_verbosity_level(a0, a1)); end
    begin uvm_severity a0; string a1; void'(h.get_action(a0, a1)); end
    begin uvm_severity a0; string a1; void'(h.get_file_handle(a0, a1)); end
    begin uvm_severity a0; uvm_action a1; h.set_severity_action(a0, a1); end
    begin string a0; uvm_action a1; h.set_id_action(a0, a1); end
    begin uvm_severity a0; string a1; uvm_action a2; h.set_severity_id_action(a0, a1, a2); end
    begin string a0; int a1; h.set_id_verbosity(a0, a1); end
    begin uvm_severity a0; string a1; int a2; h.set_severity_id_verbosity(a0, a1, a2); end
    begin UVM_FILE a0; h.set_default_file(a0); end
    begin uvm_severity a0; UVM_FILE a1; h.set_severity_file(a0, a1); end
    begin string a0; UVM_FILE a1; h.set_id_file(a0, a1); end
    begin uvm_severity a0; string a1; UVM_FILE a2; h.set_severity_id_file(a0, a1, a2); end
    begin uvm_severity a0; uvm_severity a1; h.set_severity_override(a0, a1); end
    begin uvm_severity a0; string a1; uvm_severity a2; h.set_severity_id_override(a0, a1, a2); end
    begin uvm_severity a0; string a1; string a2; string a3; int a4; string a5; int a6; uvm_report_object a7; h.report(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin  h.dump_state(); end
    begin uvm_report_object a0; uvm_severity a1; string a2; string a3; int a4; string a5; int a6; void'(h.run_hooks(a0, a1, a2, a3, a4, a5, a6)); end
endtask
task automatic uvm_anchor_api_uvm_link_base(uvm_link_base h);
    begin uvm_object a0; h.set_lhs(a0); end
    begin  void'(h.get_lhs()); end
    begin uvm_object a0; h.set_rhs(a0); end
    begin  void'(h.get_rhs()); end
    begin uvm_object a0; uvm_object a1; h.set(a0, a1); end
    begin uvm_object a0; h.do_set_lhs(a0); end
    begin  void'(h.do_get_lhs()); end
    begin uvm_object a0; h.do_set_rhs(a0); end
    begin  void'(h.do_get_rhs()); end
endtask
task automatic uvm_anchor_api_uvm_parent_child_link(uvm_parent_child_link h);
    begin uvm_object a0; uvm_object a1; string a2; void'(h.get_link(a0, a1, a2)); end
    begin uvm_object a0; h.do_set_lhs(a0); end
    begin  void'(h.do_get_lhs()); end
    begin uvm_object a0; h.do_set_rhs(a0); end
    begin  void'(h.do_get_rhs()); end
endtask
task automatic uvm_anchor_api_uvm_cause_effect_link(uvm_cause_effect_link h);
    begin uvm_object a0; uvm_object a1; string a2; void'(h.get_link(a0, a1, a2)); end
    begin uvm_object a0; h.do_set_lhs(a0); end
    begin  void'(h.do_get_lhs()); end
    begin uvm_object a0; h.do_set_rhs(a0); end
    begin  void'(h.do_get_rhs()); end
endtask
task automatic uvm_anchor_api_uvm_related_link(uvm_related_link h);
    begin uvm_object a0; uvm_object a1; string a2; void'(h.get_link(a0, a1, a2)); end
    begin uvm_object a0; h.do_set_lhs(a0); end
    begin  void'(h.do_get_lhs()); end
    begin uvm_object a0; h.do_set_rhs(a0); end
    begin  void'(h.do_get_rhs()); end
endtask
task automatic uvm_anchor_api_uvm_printer_element(uvm_printer_element h);
    begin string a0; string a1; string a2; string a3; h.set(a0, a1, a2, a3); end
    begin string a0; h.set_element_name(a0); end
    begin  void'(h.get_element_name()); end
    begin string a0; h.set_element_type_name(a0); end
    begin  void'(h.get_element_type_name()); end
    begin string a0; h.set_element_size(a0); end
    begin  void'(h.get_element_size()); end
    begin string a0; h.set_element_value(a0); end
    begin  void'(h.get_element_value()); end
endtask
task automatic uvm_anchor_api_uvm_table_printer(uvm_table_printer h);
    begin  void'(h.emit()); end
    begin  h.pop_element(); end
endtask
task automatic uvm_anchor_api_uvm_tree_printer(uvm_tree_printer h);
    begin  void'(h.emit()); end
endtask
task automatic uvm_anchor_api_uvm_line_printer(uvm_line_printer h);
endtask
task automatic uvm_anchor_api_uvm_text_recorder(uvm_text_recorder h);
    begin string a0; uvm_bitstream_t a1; uvm_radix_enum a2; int a3; h.write_attribute(a0, a1, a2, a3); end
    begin string a0; uvm_integral_t a1; uvm_radix_enum a2; int a3; h.write_attribute_int(a0, a1, a2, a3); end
    begin  void'(h.open_file()); end
    begin string a0; string a1; string a2; void'(h.create_stream(a0, a1, a2)); end
    begin int a0; string a1; logic [1023:0] a2; uvm_radix_enum a3; int a4; h.set_attribute(a0, a1, a2, a3, a4); end
    begin string a0; int a1; void'(h.check_handle_kind(a0, a1)); end
    begin string a0; int a1; string a2; string a3; string a4; time a5; void'(h.begin_tr(a0, a1, a2, a3, a4, a5)); end
    begin int a0; time a1; h.end_tr(a0, a1); end
    begin int a0; int a1; string a2; h.link_tr(a0, a1, a2); end
    begin int a0; h.free_tr(a0); end
endtask
task automatic uvm_anchor_api_uvm_tr_database(uvm_tr_database h);
    begin  void'(h.open_db()); end
    begin  void'(h.close_db()); end
    begin  void'(h.is_open()); end
    begin string a0; string a1; string a2; void'(h.open_stream(a0, a1, a2)); end
    begin uvm_tr_stream a0[$]; void'(h.get_streams(a0)); end
    begin uvm_link_base a0; h.establish_link(a0); end
endtask
task automatic uvm_anchor_api_uvm_text_tr_database(uvm_text_tr_database h);
    begin string a0; h.set_file_name(a0); end
endtask
task automatic uvm_anchor_api_uvm_tr_stream(uvm_tr_stream h);
    begin  void'(h.get_db()); end
    begin  void'(h.get_scope()); end
    begin  void'(h.get_stream_type_name()); end
    begin  h.close(); end
    begin  h.free(); end
    begin  void'(h.is_open()); end
    begin  void'(h.is_closed()); end
    begin string a0; time a1; string a2; void'(h.open_recorder(a0, a1, a2)); end
    begin uvm_recorder a0[$]; void'(h.get_recorders(a0)); end
    begin  void'(h.get_handle()); end
    begin int a0; void'(h.get_stream_from_handle(a0)); end
endtask
task automatic uvm_anchor_api_uvm_text_tr_stream(uvm_text_tr_stream h);
endtask
task automatic uvm_anchor_api_uvm_default_report_server(uvm_default_report_server h);
    begin uvm_printer a0; h.do_print(a0); end
    begin  void'(h.get_max_quit_count()); end
    begin int a0; bit a1; h.set_max_quit_count(a0, a1); end
    begin  void'(h.get_quit_count()); end
    begin int a0; h.set_quit_count(a0); end
    begin  h.incr_quit_count(); end
    begin  h.reset_quit_count(); end
    begin  void'(h.is_quit_count_reached()); end
    begin uvm_severity a0; void'(h.get_severity_count(a0)); end
    begin uvm_severity a0; int a1; h.set_severity_count(a0, a1); end
    begin uvm_severity a0; h.incr_severity_count(a0); end
    begin  h.reset_severity_counts(); end
    begin string a0; void'(h.get_id_count(a0)); end
    begin string a0; int a1; h.set_id_count(a0, a1); end
    begin string a0; h.incr_id_count(a0); end
    begin uvm_tr_database a0; h.set_message_database(a0); end
    begin  void'(h.get_message_database()); end
    begin uvm_severity a0[$]; h.get_severity_set(a0); end
    begin string a0[$]; h.get_id_set(a0); end
    begin UVM_FILE a0; string a1; h.f_display(a0, a1); end
    begin uvm_report_message a0; h.process_report_message(a0); end
    begin uvm_report_message a0; string a1; h.execute_report_message(a0, a1); end
    begin uvm_report_message a0; string a1; void'(h.compose_report_message(a0, a1)); end
    begin UVM_FILE a0; h.report_summarize(a0); end
    begin UVM_FILE a0; h.summarize(a0); end
endtask
task automatic uvm_anchor_api_uvm_default_factory(uvm_default_factory h);
    begin uvm_object_wrapper a0; h.register(a0); end
    begin uvm_object_wrapper a0; uvm_object_wrapper a1; string a2; h.set_inst_override_by_type(a0, a1, a2); end
    begin string a0; string a1; string a2; h.set_inst_override_by_name(a0, a1, a2); end
    begin uvm_object_wrapper a0; uvm_object_wrapper a1; bit a2; h.set_type_override_by_type(a0, a1, a2); end
    begin string a0; string a1; bit a2; h.set_type_override_by_name(a0, a1, a2); end
    begin string a0; uvm_object_wrapper a1; h.set_type_alias(a0, a1); end
    begin string a0; uvm_object_wrapper a1; string a2; h.set_inst_alias(a0, a1, a2); end
    begin uvm_object_wrapper a0; string a1; string a2; void'(h.create_object_by_type(a0, a1, a2)); end
    begin uvm_object_wrapper a0; string a1; string a2; uvm_component a3; void'(h.create_component_by_type(a0, a1, a2, a3)); end
    begin string a0; string a1; string a2; void'(h.create_object_by_name(a0, a1, a2)); end
    begin string a0; string a1; string a2; uvm_component a3; void'(h.create_component_by_name(a0, a1, a2, a3)); end
    begin string a0; void'(h.is_type_name_registered(a0)); end
    begin uvm_object_wrapper a0; void'(h.is_type_registered(a0)); end
    begin uvm_object_wrapper a0; string a1; string a2; h.debug_create_by_type(a0, a1, a2); end
    begin string a0; string a1; string a2; h.debug_create_by_name(a0, a1, a2); end
    begin uvm_object_wrapper a0; string a1; void'(h.find_override_by_type(a0, a1)); end
    begin string a0; string a1; void'(h.find_override_by_name(a0, a1)); end
    begin string a0; void'(h.find_wrapper_by_name(a0)); end
    begin int a0; h.print(a0); end
    begin uvm_object_wrapper a0; string a1; uvm_object_wrapper a2; string a3; string a4; void'(h.check_inst_override_exists(a0, a1, a2, a3, a4)); end
endtask
task automatic uvm_anchor_api_uvm_object_wrapper(uvm_object_wrapper h);
    begin string a0; void'(h.create_object(a0)); end
    begin string a0; uvm_component a1; void'(h.create_component(a0, a1)); end
    begin  h.initialize(); end
endtask
task automatic uvm_anchor_api_uvm_objection_callback(uvm_objection_callback h);
    begin uvm_objection a0; uvm_object a1; uvm_object a2; string a3; int a4; h.raised(a0, a1, a2, a3, a4); end
    begin uvm_objection a0; uvm_object a1; uvm_object a2; string a3; int a4; h.dropped(a0, a1, a2, a3, a4); end
    begin uvm_objection a0; uvm_object a1; uvm_object a2; string a3; int a4; h.all_dropped(a0, a1, a2, a3, a4); end
endtask
task automatic uvm_anchor_api_uvm_objection_events(uvm_objection_events h);
endtask
task automatic uvm_anchor_api_uvm_callback(uvm_callback h);
    begin int a0; void'(h.callback_mode(a0)); end
    begin  void'(h.is_enabled()); end
endtask
task automatic uvm_anchor_api_uvm_phase_state_change(uvm_phase_state_change h);
    begin  void'(h.get_state()); end
    begin  void'(h.get_prev_state()); end
    begin  void'(h.jump_to()); end
endtask
task automatic uvm_anchor_api_uvm_phase_cb(uvm_phase_cb h);
    begin uvm_phase a0; uvm_phase_state_change a1; h.phase_state_change(a0, a1); end
endtask
task automatic uvm_anchor_api_uvm_resource_base(uvm_resource_base h);
    begin  void'(h.get_type_handle()); end
    begin  h.set_read_only(); end
    begin  h.set_read_write(); end
    begin  void'(h.is_read_only()); end
    begin  h.wait_modified(); end
    begin  void'(h.convert2string()); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_object a0; h.record_read_access(a0); end
    begin uvm_object a0; h.record_write_access(a0); end
    begin  h.print_accessors(); end
    begin uvm_resource_types::access_t a0; h.init_access_record(a0); end
    begin string a0; h.set_scope(a0); end
    begin  void'(h.get_scope()); end
    begin string a0; void'(h.match_scope(a0)); end
    begin uvm_resource_types::priority_e a0; h.set_priority(a0); end
endtask
task automatic uvm_anchor_api_uvm_resource_types(uvm_resource_types h);
endtask
task automatic uvm_anchor_api_uvm_resource_options(uvm_resource_options h);
    begin  h.turn_on_auditing(); end
    begin  h.turn_off_auditing(); end
    begin  void'(h.is_auditing()); end
endtask
task automatic uvm_anchor_api_uvm_resource_pool(uvm_resource_pool h);
    begin  void'(h.get()); end
    begin string a0; void'(h.spell_check(a0)); end
    begin uvm_resource_base a0; uvm_resource_types::override_t a1; h.set(a0, a1); end
    begin uvm_resource_base a0; string a1; h.set_scope(a0, a1); end
    begin uvm_resource_base a0; string a1; h.set_override(a0, a1); end
    begin uvm_resource_base a0; string a1; h.set_name_override(a0, a1); end
    begin uvm_resource_base a0; string a1; h.set_type_override(a0, a1); end
    begin uvm_resource_base a0; string a1; void'(h.get_scope(a0, a1)); end
    begin uvm_resource_base a0; h.delete(a0); end
    begin string a0; string a1; uvm_resource_base a2; h.push_get_record(a0, a1, a2); end
    begin  h.dump_get_records(); end
    begin string a0; string a1; uvm_resource_base a2; bit a3; void'(h.lookup_name(a0, a1, a2, a3)); end
    begin uvm_resource_types::rsrc_q_t a0; void'(h.get_highest_precedence(a0)); end
    begin uvm_resource_types::rsrc_q_t a0; h.sort_by_precedence(a0); end
    begin uvm_resource_types::rsrc_sv_q_t a0; h.sort_by_precedence_q(a0); end
    begin string a0; string a1; uvm_resource_base a2; bit a3; void'(h.get_by_name(a0, a1, a2, a3)); end
    begin string a0; uvm_resource_base a1; void'(h.lookup_type(a0, a1)); end
    begin string a0; uvm_resource_base a1; void'(h.get_by_type(a0, a1)); end
    begin string a0; string a1; uvm_resource_base a2; void'(h.lookup_regex_names(a0, a1, a2)); end
    begin string a0; string a1; void'(h.lookup_regex(a0, a1)); end
    begin string a0; void'(h.lookup_scope(a0)); end
    begin uvm_resource_base a0; uvm_resource_types::priority_e a1; h.set_priority_type(a0, a1); end
    begin uvm_resource_base a0; uvm_resource_types::priority_e a1; h.set_priority_name(a0, a1); end
    begin uvm_resource_base a0; uvm_resource_types::priority_e a1; h.set_priority(a0, a1); end
    begin int unsigned a0; h.set_default_precedence(a0); end
    begin  void'(h.get_default_precedence()); end
    begin uvm_resource_base a0; int unsigned a1; h.set_precedence(a0, a1); end
    begin uvm_resource_base a0; void'(h.get_precedence(a0)); end
    begin  void'(h.find_unused_resources()); end
    begin uvm_resource_types::rsrc_q_t a0; bit a1; h.print_resources(a0, a1); end
    begin bit a0; uvm_printer a1; h.dump(a0, a1); end
endtask
task automatic uvm_anchor_api_uvm_config_db_options(uvm_config_db_options h);
    begin  h.turn_on_tracing(); end
    begin  h.turn_off_tracing(); end
    begin  void'(h.is_tracing()); end
endtask
task automatic uvm_anchor_api_uvm_resource_db_options(uvm_resource_db_options h);
    begin  h.turn_on_tracing(); end
    begin  h.turn_off_tracing(); end
    begin  void'(h.is_tracing()); end
endtask
task automatic uvm_anchor_api_uvm_default_coreservice_t(uvm_default_coreservice_t h);
    begin  void'(h.get_factory()); end
    begin uvm_factory a0; h.set_factory(a0); end
    begin  void'(h.get_default_tr_database()); end
    begin uvm_tr_database a0; h.set_default_tr_database(a0); end
    begin  void'(h.get_report_server()); end
    begin uvm_report_server a0; h.set_report_server(a0); end
    begin  void'(h.get_root()); end
    begin uvm_visitor#(uvm_component) a0; h.set_component_visitor(a0); end
    begin  void'(h.get_component_visitor()); end
    begin uvm_printer a0; h.set_default_printer(a0); end
    begin  void'(h.get_default_printer()); end
    begin uvm_packer a0; h.set_default_packer(a0); end
    begin  void'(h.get_default_packer()); end
    begin uvm_comparer a0; h.set_default_comparer(a0); end
    begin  void'(h.get_default_comparer()); end
    begin int a0; h.set_phase_max_ready_to_end(a0); end
    begin  void'(h.get_phase_max_ready_to_end()); end
    begin uvm_resource_pool a0; h.set_resource_pool(a0); end
    begin  void'(h.get_resource_pool()); end
    begin int unsigned a0; h.set_resource_pool_default_precedence(a0); end
    begin  void'(h.get_resource_pool_default_precedence()); end
    begin  void'(h.get_phase_hopper()); end
    begin  void'(h.get_global_seed()); end
    begin  void'(h.get_uvm_seeding()); end
    begin bit a0; h.set_uvm_seeding(a0); end
    begin uvm_copier a0; h.set_default_copier(a0); end
    begin  void'(h.get_default_copier()); end
endtask
task automatic uvm_anchor_api_uvm_task_phase(uvm_task_phase h);
    begin uvm_component a0; uvm_phase a1; uvm_phase_state a2; h.traverse(a0, a1, a2); end
    begin uvm_component a0; uvm_phase a1; h.execute(a0, a1); end
endtask
task automatic uvm_anchor_api_uvm_topdown_phase(uvm_topdown_phase h);
    begin uvm_component a0; uvm_phase a1; uvm_phase_state a2; h.traverse(a0, a1, a2); end
    begin uvm_component a0; uvm_phase a1; h.execute(a0, a1); end
endtask
task automatic uvm_anchor_api_uvm_bottomup_phase(uvm_bottomup_phase h);
    begin uvm_component a0; uvm_phase a1; uvm_phase_state a2; h.traverse(a0, a1, a2); end
    begin uvm_component a0; uvm_phase a1; h.execute(a0, a1); end
endtask
task automatic uvm_anchor_api_uvm_run_test_callback(uvm_run_test_callback h);
    begin  h.pre_run_test(); end
    begin  h.post_run_test(); end
    begin  h.pre_abort(); end
    begin uvm_run_test_callback a0; void'(h.add(a0)); end
    begin uvm_run_test_callback a0; void'(h.delete(a0)); end
endtask
task automatic uvm_anchor_api_uvm_port_component_base(uvm_port_component_base h);
    begin uvm_port_list a0; h.get_connected_to(a0); end
    begin uvm_port_list a0; h.get_provided_to(a0); end
    begin  void'(h.is_port()); end
    begin  void'(h.is_export()); end
    begin  void'(h.is_imp()); end
    begin  void'(h.use_automatic_config()); end
    begin uvm_phase a0; h.do_task_phase(a0); end
endtask
task automatic uvm_anchor_api_uvm_report_message_element_container(uvm_report_message_element_container h);
    begin  void'(h.size()); end
    begin int a0; h.delete(a0); end
    begin  h.delete_elements(); end
    begin  void'(h.get_elements()); end
    begin string a0; uvm_bitstream_t a1; int a2; uvm_radix_enum a3; uvm_action a4; h.add_int(a0, a1, a2, a3, a4); end
    begin string a0; string a1; uvm_action a2; h.add_string(a0, a1, a2); end
    begin string a0; uvm_object a1; uvm_action a2; h.add_object(a0, a1, a2); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_recorder a0; h.do_record(a0); end
    begin uvm_object a0; h.do_copy(a0); end
endtask
task automatic uvm_anchor_api_uvm_report_message_int_element(uvm_report_message_int_element h);
    begin int a0; uvm_radix_enum a1; void'(h.get_value(a0, a1)); end
    begin uvm_bitstream_t a0; int a1; uvm_radix_enum a2; h.set_value(a0, a1, a2); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_recorder a0; h.do_record(a0); end
    begin uvm_report_message_element_base a0; h.do_copy(a0); end
    begin  void'(h.do_clone()); end
endtask
task automatic uvm_anchor_api_uvm_report_message_string_element(uvm_report_message_string_element h);
    begin  void'(h.get_value()); end
    begin string a0; h.set_value(a0); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_recorder a0; h.do_record(a0); end
    begin uvm_report_message_element_base a0; h.do_copy(a0); end
    begin  void'(h.do_clone()); end
endtask
task automatic uvm_anchor_api_uvm_report_message_object_element(uvm_report_message_object_element h);
    begin  void'(h.get_value()); end
    begin uvm_object a0; h.set_value(a0); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_recorder a0; h.do_record(a0); end
    begin uvm_report_message_element_base a0; h.do_copy(a0); end
    begin  void'(h.do_clone()); end
endtask
task automatic uvm_anchor_api_uvm_sequence_library_cfg(uvm_sequence_library_cfg h);
endtask
task automatic uvm_anchor_api_uvm_packer_array_extension(uvm_packer_array_extension h);
    begin  void'(h.get()); end
endtask
task automatic uvm_anchor_api_uvm_field_op(uvm_field_op h);
    begin uvm_field_flag_t a0; uvm_policy a1; uvm_object a2; h.set(a0, a1, a2); end
    begin  void'(h.get_op_name()); end
    begin  void'(h.get_op_type()); end
    begin  void'(h.get_policy()); end
    begin  void'(h.get_rhs()); end
    begin  void'(h.user_hook_enabled()); end
    begin  h.disable_user_hook(); end
    begin  h.flush(); end
endtask
task automatic uvm_anchor_api_uvm_event(uvm_event#(uvm_object) h);
    begin bit a0; h.reset(a0); end
    begin uvm_object a0; h.wait_trigger_data(a0); end
    begin uvm_object a0; h.wait_ptrigger_data(a0); end
    begin uvm_object a0; h.trigger(a0); end
    begin  void'(h.get_trigger_data()); end
    begin  void'(h.get_default_data()); end
    begin uvm_object a0; h.set_default_data(a0); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_event_callback#(uvm_object) a0; bit a1; h.add_callback(a0, a1); end
    begin uvm_event_callback#(uvm_object) a0; h.delete_callback(a0); end
endtask
task automatic uvm_anchor_api_uvm_pool(uvm_pool#(string,uvm_object) h);
    begin  void'(h.get_global_pool()); end
    begin string a0; void'(h.get_global(a0)); end
    begin string a0; void'(h.get(a0)); end
    begin string a0; uvm_object a1; h.add(a0, a1); end
    begin  void'(h.num()); end
    begin string a0; h.delete(a0); end
    begin string a0; void'(h.exists(a0)); end
    begin string a0; void'(h.first(a0)); end
    begin string a0; void'(h.last(a0)); end
    begin string a0; void'(h.next(a0)); end
    begin string a0; void'(h.prev(a0)); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_printer a0; h.do_print(a0); end
endtask
task automatic uvm_anchor_api_uvm_object_string_pool(uvm_event_pool h);
    begin  void'(h.get_global_pool()); end
    begin string a0; void'(h.get_global(a0)); end
    begin string a0; void'(h.get(a0)); end
    begin string a0; h.delete(a0); end
    begin uvm_printer a0; h.do_print(a0); end
endtask
task automatic uvm_anchor_api_uvm_queue(uvm_queue#(uvm_object) h);
    begin  void'(h.get_global_queue()); end
    begin int a0; void'(h.get_global(a0)); end
    begin int a0; void'(h.get(a0)); end
    begin  void'(h.size()); end
    begin int a0; uvm_object a1; h.insert(a0, a1); end
    begin int a0; h.delete(a0); end
    begin  void'(h.pop_front()); end
    begin  void'(h.pop_back()); end
    begin uvm_object a0; h.push_front(a0); end
    begin uvm_object a0; h.push_back(a0); end
    begin  h.wait_until_not_empty(); end
    begin uvm_object a0; h.do_copy(a0); end
    begin  void'(h.convert2string()); end
endtask
task automatic uvm_anchor_api(); uvm_anchor_api_uvm_component(null); uvm_anchor_api_uvm_object(null); uvm_anchor_api_uvm_report_object(null); uvm_anchor_api_uvm_phase(null); uvm_anchor_api_uvm_objection(null); uvm_anchor_api_uvm_root(null); uvm_anchor_api_uvm_factory(null); uvm_anchor_api_uvm_report_catcher(null); uvm_anchor_api_uvm_report_server(null); uvm_anchor_api_uvm_report_message(null); uvm_anchor_api_uvm_cmdline_processor(null); uvm_anchor_api_uvm_event_base(null); uvm_anchor_api_uvm_barrier(null); uvm_anchor_api_uvm_transaction(null); uvm_anchor_api_uvm_domain(null); uvm_anchor_api_uvm_comparer(null); uvm_anchor_api_uvm_printer(null); uvm_anchor_api_uvm_packer(null); uvm_anchor_api_uvm_recorder(null); uvm_anchor_api_uvm_coreservice_t(null); uvm_anchor_api_uvm_sequence_item(null); uvm_anchor_api_uvm_sequence_base(null); uvm_anchor_api_uvm_sequencer_base(null); uvm_anchor_api_uvm_sequence_library(null); uvm_anchor_api_uvm_agent(null); uvm_anchor_api_uvm_policy(null); uvm_anchor_api_uvm_copier(null); uvm_anchor_api_uvm_heartbeat(null); uvm_anchor_api_uvm_report_handler(null); uvm_anchor_api_uvm_link_base(null); uvm_anchor_api_uvm_parent_child_link(null); uvm_anchor_api_uvm_cause_effect_link(null); uvm_anchor_api_uvm_related_link(null); uvm_anchor_api_uvm_printer_element(null); uvm_anchor_api_uvm_table_printer(null); uvm_anchor_api_uvm_tree_printer(null); uvm_anchor_api_uvm_line_printer(null); uvm_anchor_api_uvm_text_recorder(null); uvm_anchor_api_uvm_tr_database(null); uvm_anchor_api_uvm_text_tr_database(null); uvm_anchor_api_uvm_tr_stream(null); uvm_anchor_api_uvm_text_tr_stream(null); uvm_anchor_api_uvm_default_report_server(null); uvm_anchor_api_uvm_default_factory(null); uvm_anchor_api_uvm_object_wrapper(null); uvm_anchor_api_uvm_objection_callback(null); uvm_anchor_api_uvm_objection_events(null); uvm_anchor_api_uvm_callback(null); uvm_anchor_api_uvm_phase_state_change(null); uvm_anchor_api_uvm_phase_cb(null); uvm_anchor_api_uvm_resource_base(null); uvm_anchor_api_uvm_resource_types(null); uvm_anchor_api_uvm_resource_options(null); uvm_anchor_api_uvm_resource_pool(null); uvm_anchor_api_uvm_config_db_options(null); uvm_anchor_api_uvm_resource_db_options(null); uvm_anchor_api_uvm_default_coreservice_t(null); uvm_anchor_api_uvm_task_phase(null); uvm_anchor_api_uvm_topdown_phase(null); uvm_anchor_api_uvm_bottomup_phase(null); uvm_anchor_api_uvm_run_test_callback(null); uvm_anchor_api_uvm_port_component_base(null); uvm_anchor_api_uvm_report_message_element_container(null); uvm_anchor_api_uvm_report_message_int_element(null); uvm_anchor_api_uvm_report_message_string_element(null); uvm_anchor_api_uvm_report_message_object_element(null); uvm_anchor_api_uvm_sequence_library_cfg(null); uvm_anchor_api_uvm_packer_array_extension(null); uvm_anchor_api_uvm_field_op(null); uvm_anchor_api_uvm_event(null); uvm_anchor_api_uvm_pool(null); uvm_anchor_api_uvm_object_string_pool(null); uvm_anchor_api_uvm_queue(null); endtask
`ifndef UVM_NO_REG
class uvm_anchor_r extends uvm_reg;
  virtual function void set_offset(uvm_reg_map map, uvm_reg_addr_t offset, bit unmapped = 0); void'(process::self()); super.set_offset(map, offset, unmapped); endfunction
  virtual function void set_parent(uvm_reg_block blk_parent, uvm_reg_file regfile_parent); void'(process::self()); super.set_parent(blk_parent, regfile_parent); endfunction
  virtual function void add_field(uvm_reg_field field); void'(process::self()); super.add_field(field); endfunction
  virtual function void add_map(uvm_reg_map map); void'(process::self()); super.add_map(map); endfunction
  virtual function void unregister(uvm_reg_map map); void'(process::self()); super.unregister(map); endfunction
  virtual function string get_full_name(); void'(process::self()); return super.get_full_name(); endfunction
  virtual function uvm_reg_block get_parent(); void'(process::self()); return super.get_parent(); endfunction
  virtual function uvm_reg_block get_block(); void'(process::self()); return super.get_block(); endfunction
  virtual function uvm_reg_file get_regfile(); void'(process::self()); return super.get_regfile(); endfunction
  virtual function int get_n_maps(); void'(process::self()); return super.get_n_maps(); endfunction
  virtual function void get_maps(ref uvm_reg_map maps[$]); void'(process::self()); super.get_maps(maps); endfunction
  virtual function uvm_reg_map get_local_map(uvm_reg_map map); void'(process::self()); return super.get_local_map(map); endfunction
  virtual function uvm_reg_map get_default_map(); void'(process::self()); return super.get_default_map(); endfunction
  virtual function string get_rights(uvm_reg_map map = null); void'(process::self()); return super.get_rights(map); endfunction
  virtual function int unsigned get_n_bits(); void'(process::self()); return super.get_n_bits(); endfunction
  virtual function int unsigned get_n_bytes(); void'(process::self()); return super.get_n_bytes(); endfunction
  virtual function void get_fields(ref uvm_reg_field fields[$]); void'(process::self()); super.get_fields(fields); endfunction
  virtual function uvm_reg_field get_field_by_name(string name); void'(process::self()); return super.get_field_by_name(name); endfunction
  virtual function uvm_reg_addr_t get_offset(uvm_reg_map map = null); void'(process::self()); return super.get_offset(map); endfunction
  virtual function uvm_reg_addr_t get_address(uvm_reg_map map = null); void'(process::self()); return super.get_address(map); endfunction
  virtual function int get_addresses(uvm_reg_map map = null, ref uvm_reg_addr_t addr[]); void'(process::self()); return super.get_addresses(map, addr); endfunction
  virtual function void set(uvm_reg_data_t value, string fname = "", int lineno = 0); void'(process::self()); super.set(value, fname, lineno); endfunction
  virtual function uvm_reg_data_t get(string fname = "", int lineno = 0); void'(process::self()); return super.get(fname, lineno); endfunction
  virtual function uvm_reg_data_t get_mirrored_value(string fname = "", int lineno = 0); void'(process::self()); return super.get_mirrored_value(fname, lineno); endfunction
  virtual function bit needs_update(); void'(process::self()); return super.needs_update(); endfunction
  virtual function void reset(string kind = "HARD"); void'(process::self()); super.reset(kind); endfunction
  virtual function uvm_reg_data_t get_reset(string kind = "HARD"); void'(process::self()); return super.get_reset(kind); endfunction
  virtual function bit has_reset(string kind = "HARD", bit delete = 0); void'(process::self()); return super.has_reset(kind, delete); endfunction
  virtual function void set_reset(uvm_reg_data_t value, string kind = "HARD"); void'(process::self()); super.set_reset(value, kind); endfunction
  virtual task  write(output uvm_status_e status, input uvm_reg_data_t value, input uvm_door_e path = UVM_DEFAULT_DOOR, input uvm_reg_map map = null, input uvm_sequence_base parent = null, input int prior = -1, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.write(status, value, path, map, parent, prior, extension, fname, lineno); endtask
  virtual task  read(output uvm_status_e status, output uvm_reg_data_t value, input uvm_door_e path = UVM_DEFAULT_DOOR, input uvm_reg_map map = null, input uvm_sequence_base parent = null, input int prior = -1, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.read(status, value, path, map, parent, prior, extension, fname, lineno); endtask
  virtual task  poke(output uvm_status_e status, input uvm_reg_data_t value, input string kind = "", input uvm_sequence_base parent = null, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.poke(status, value, kind, parent, extension, fname, lineno); endtask
  virtual task  peek(output uvm_status_e status, output uvm_reg_data_t value, input string kind = "", input uvm_sequence_base parent = null, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.peek(status, value, kind, parent, extension, fname, lineno); endtask
  virtual task  update(output uvm_status_e status, input uvm_door_e path = UVM_DEFAULT_DOOR, input uvm_reg_map map = null, input uvm_sequence_base parent = null, input int prior = -1, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.update(status, path, map, parent, prior, extension, fname, lineno); endtask
  virtual task  mirror(output uvm_status_e status, input uvm_check_e check = UVM_NO_CHECK, input uvm_door_e path = UVM_DEFAULT_DOOR, input uvm_reg_map map = null, input uvm_sequence_base parent = null, input int prior = -1, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.mirror(status, check, path, map, parent, prior, extension, fname, lineno); endtask
  virtual function bit predict(uvm_reg_data_t value, uvm_reg_byte_en_t be = -1, uvm_predict_e kind = UVM_PREDICT_DIRECT, uvm_door_e path = UVM_FRONTDOOR, uvm_reg_map map = null, string fname = "", int lineno = 0); void'(process::self()); return super.predict(value, be, kind, path, map, fname, lineno); endfunction
  virtual function bit Xcheck_accessX(input uvm_reg_item rw, output uvm_reg_map_info map_info); void'(process::self()); return super.Xcheck_accessX(rw, map_info); endfunction
  virtual function bit do_check(uvm_reg_data_t expected, uvm_reg_data_t actual, uvm_reg_map map); void'(process::self()); return super.do_check(expected, actual, map); endfunction
  virtual task  do_write(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.do_write(rw); endtask
  virtual task  do_read(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.do_read(rw); endtask
  virtual function void do_predict(uvm_reg_item rw, uvm_predict_e kind = UVM_PREDICT_DIRECT, uvm_reg_byte_en_t be = -1); void'(process::self()); super.do_predict(rw, kind, be); endfunction
  virtual task  backdoor_read(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.backdoor_read(rw); endtask
  virtual task  backdoor_write(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.backdoor_write(rw); endtask
  virtual function uvm_status_e backdoor_read_func(uvm_reg_item rw); void'(process::self()); return super.backdoor_read_func(rw); endfunction
  virtual task  backdoor_watch(); void'(process::self()); #1; @(uvm_anchor_ev); super.backdoor_watch(); endtask
  protected virtual function void add_coverage(uvm_reg_cvr_t models); void'(process::self()); super.add_coverage(models); endfunction
  virtual function bit has_coverage(uvm_reg_cvr_t models); void'(process::self()); return super.has_coverage(models); endfunction
  virtual function uvm_reg_cvr_t set_coverage(uvm_reg_cvr_t is_on); void'(process::self()); return super.set_coverage(is_on); endfunction
  virtual function bit get_coverage(uvm_reg_cvr_t is_on); void'(process::self()); return super.get_coverage(is_on); endfunction
  protected virtual function void sample(uvm_reg_data_t data, uvm_reg_data_t byte_en, bit is_read, uvm_reg_map map); void'(process::self()); super.sample(data, byte_en, is_read, map); endfunction
  virtual function void sample_values(); void'(process::self()); super.sample_values(); endfunction
  virtual task  pre_write(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_write(rw); endtask
  virtual task  post_write(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.post_write(rw); endtask
  virtual task  pre_read(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_read(rw); endtask
  virtual task  post_read(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.post_read(rw); endtask
  virtual function void do_print(uvm_printer printer); void'(process::self()); super.do_print(printer); endfunction
  virtual function string convert2string(); void'(process::self()); return super.convert2string(); endfunction
  virtual function void do_copy(uvm_object rhs); void'(process::self()); super.do_copy(rhs); endfunction
  virtual function bit do_compare(uvm_object rhs, uvm_comparer comparer); void'(process::self()); return super.do_compare(rhs, comparer); endfunction
  virtual function void do_pack(uvm_packer packer); void'(process::self()); super.do_pack(packer); endfunction
  virtual function void do_unpack(uvm_packer packer); void'(process::self()); super.do_unpack(packer); endfunction
  function new(string name=""); super.new(name,32,0); endfunction
endclass
class uvm_anchor_b extends uvm_reg_block;
  virtual function uvm_reg_map create_map(string name, uvm_reg_addr_t base_addr, int unsigned n_bytes, uvm_endianness_e endian, bit byte_addressing = 1); void'(process::self()); return super.create_map(name, base_addr, n_bytes, endian, byte_addressing); endfunction
  virtual function void set_parent(uvm_reg_block parent); void'(process::self()); super.set_parent(parent); endfunction
  virtual function void lock_model(); void'(process::self()); super.lock_model(); endfunction
  virtual function void unlock_model(); void'(process::self()); super.unlock_model(); endfunction
  virtual task  wait_for_lock(); void'(process::self()); #1; @(uvm_anchor_ev); super.wait_for_lock(); endtask
  virtual function string get_full_name(); void'(process::self()); return super.get_full_name(); endfunction
  virtual function uvm_reg_block get_parent(); void'(process::self()); return super.get_parent(); endfunction
  virtual function void get_blocks(ref uvm_reg_block blks[$], input uvm_hier_e hier=UVM_HIER); void'(process::self()); super.get_blocks(blks, hier); endfunction
  virtual function void get_maps(ref uvm_reg_map maps[$]); void'(process::self()); super.get_maps(maps); endfunction
  virtual function void get_registers(ref uvm_reg regs[$], input uvm_hier_e hier=UVM_HIER); void'(process::self()); super.get_registers(regs, hier); endfunction
  virtual function void get_fields(ref uvm_reg_field fields[$], input uvm_hier_e hier=UVM_HIER); void'(process::self()); super.get_fields(fields, hier); endfunction
  virtual function void get_memories(ref uvm_mem mems[$], input uvm_hier_e hier=UVM_HIER); void'(process::self()); super.get_memories(mems, hier); endfunction
  virtual function void get_virtual_registers(ref uvm_vreg regs[$], input uvm_hier_e hier=UVM_HIER); void'(process::self()); super.get_virtual_registers(regs, hier); endfunction
  virtual function void get_virtual_fields(ref uvm_vreg_field fields[$], input uvm_hier_e hier=UVM_HIER); void'(process::self()); super.get_virtual_fields(fields, hier); endfunction
  virtual function uvm_reg_block get_block_by_name(string name); void'(process::self()); return super.get_block_by_name(name); endfunction
  virtual function uvm_reg_map get_map_by_name(string name); void'(process::self()); return super.get_map_by_name(name); endfunction
  virtual function uvm_reg get_reg_by_name(string name); void'(process::self()); return super.get_reg_by_name(name); endfunction
  virtual function uvm_reg_field get_field_by_name(string name); void'(process::self()); return super.get_field_by_name(name); endfunction
  virtual function uvm_mem get_mem_by_name(string name); void'(process::self()); return super.get_mem_by_name(name); endfunction
  virtual function uvm_vreg get_vreg_by_name(string name); void'(process::self()); return super.get_vreg_by_name(name); endfunction
  virtual function uvm_vreg_field get_vfield_by_name(string name); void'(process::self()); return super.get_vfield_by_name(name); endfunction
  protected virtual function void add_coverage(uvm_reg_cvr_t models); void'(process::self()); super.add_coverage(models); endfunction
  virtual function bit has_coverage(uvm_reg_cvr_t models); void'(process::self()); return super.has_coverage(models); endfunction
  virtual function uvm_reg_cvr_t set_coverage(uvm_reg_cvr_t is_on); void'(process::self()); return super.set_coverage(is_on); endfunction
  virtual function bit get_coverage(uvm_reg_cvr_t is_on = UVM_CVR_ALL); void'(process::self()); return super.get_coverage(is_on); endfunction
  protected virtual function void sample(uvm_reg_addr_t offset, bit is_read, uvm_reg_map map); void'(process::self()); super.sample(offset, is_read, map); endfunction
  virtual function void sample_values(); void'(process::self()); super.sample_values(); endfunction
  virtual function uvm_door_e get_default_door(); void'(process::self()); return super.get_default_door(); endfunction
  virtual function void set_default_door(uvm_door_e door); void'(process::self()); super.set_default_door(door); endfunction
  virtual function uvm_path_e get_default_path(); void'(process::self()); return super.get_default_path(); endfunction
  virtual function void reset(string kind = "HARD"); void'(process::self()); super.reset(kind); endfunction
  virtual function bit needs_update(); void'(process::self()); return super.needs_update(); endfunction
  virtual task  update(output uvm_status_e status, input uvm_door_e path = UVM_DEFAULT_DOOR, input uvm_sequence_base parent = null, input int prior = -1, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.update(status, path, parent, prior, extension, fname, lineno); endtask
  virtual task  mirror(output uvm_status_e status, input uvm_check_e check = UVM_NO_CHECK, input uvm_door_e path = UVM_DEFAULT_DOOR, input uvm_sequence_base parent = null, input int prior = -1, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.mirror(status, check, path, parent, prior, extension, fname, lineno); endtask
  virtual task  write_reg_by_name( output uvm_status_e status, input string name, input uvm_reg_data_t data, input uvm_door_e path = UVM_DEFAULT_DOOR, input uvm_reg_map map = null, input uvm_sequence_base parent = null, input int prior = -1, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.write_reg_by_name(status, name, data, path, map, parent, prior, extension, fname, lineno); endtask
  virtual task  read_reg_by_name( output uvm_status_e status, input string name, output uvm_reg_data_t data, input uvm_door_e path = UVM_DEFAULT_DOOR, input uvm_reg_map map = null, input uvm_sequence_base parent = null, input int prior = -1, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.read_reg_by_name(status, name, data, path, map, parent, prior, extension, fname, lineno); endtask
  virtual task  write_mem_by_name( output uvm_status_e status, input string name, input uvm_reg_addr_t offset, input uvm_reg_data_t data, input uvm_door_e path = UVM_DEFAULT_DOOR, input uvm_reg_map map = null, input uvm_sequence_base parent = null, input int prior = -1, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.write_mem_by_name(status, name, offset, data, path, map, parent, prior, extension, fname, lineno); endtask
  virtual task  read_mem_by_name( output uvm_status_e status, input string name, input uvm_reg_addr_t offset, output uvm_reg_data_t data, input uvm_door_e path = UVM_DEFAULT_DOOR, input uvm_reg_map map = null, input uvm_sequence_base parent = null, input int prior = -1, input uvm_object extension = null, input string fname = "", input int lineno = 0); void'(process::self()); #1; @(uvm_anchor_ev); super.read_mem_by_name(status, name, offset, data, path, map, parent, prior, extension, fname, lineno); endtask
  virtual task  readmemh(string filename); void'(process::self()); #1; @(uvm_anchor_ev); super.readmemh(filename); endtask
  virtual task  writememh(string filename); void'(process::self()); #1; @(uvm_anchor_ev); super.writememh(filename); endtask
  virtual function void do_print(uvm_printer printer); void'(process::self()); super.do_print(printer); endfunction
  virtual function void do_copy(uvm_object rhs); void'(process::self()); super.do_copy(rhs); endfunction
  virtual function bit do_compare(uvm_object rhs, uvm_comparer comparer); void'(process::self()); return super.do_compare(rhs, comparer); endfunction
  virtual function void do_pack(uvm_packer packer); void'(process::self()); super.do_pack(packer); endfunction
  virtual function void do_unpack(uvm_packer packer); void'(process::self()); super.do_unpack(packer); endfunction
  virtual function string convert2string(); void'(process::self()); return super.convert2string(); endfunction
  virtual function void set_lock(bit v); void'(process::self()); super.set_lock(v); endfunction
  virtual function void unregister(uvm_reg_map m); void'(process::self()); super.unregister(m); endfunction
  function new(string name=""); super.new(name); endfunction
endclass
class uvm_anchor_ad extends uvm_reg_adapter;
  virtual function uvm_sequence_item reg2bus(const ref uvm_reg_bus_op rw); void'(process::self());  endfunction
  virtual function void bus2reg(uvm_sequence_item bus_item, ref uvm_reg_bus_op rw); void'(process::self());  endfunction
  virtual function uvm_reg_item get_item(); void'(process::self()); return super.get_item(); endfunction
  virtual function void m_set_item(uvm_reg_item item); void'(process::self()); super.m_set_item(item); endfunction
  function new(string name=""); super.new(name); endfunction
endclass
class uvm_anchor_cb extends uvm_reg_cbs;
  virtual task  pre_write(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_write(rw); endtask
  virtual task  post_write(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.post_write(rw); endtask
  virtual task  pre_read(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.pre_read(rw); endtask
  virtual task  post_read(uvm_reg_item rw); void'(process::self()); #1; @(uvm_anchor_ev); super.post_read(rw); endtask
  virtual function void post_predict(input uvm_reg_field fld, input uvm_reg_data_t previous, inout uvm_reg_data_t value, input uvm_predict_e kind, input uvm_door_e path, input uvm_reg_map map); void'(process::self()); super.post_predict(fld, previous, value, kind, path, map); endfunction
  virtual function void encode(ref uvm_reg_data_t data[]); void'(process::self()); super.encode(data); endfunction
  virtual function void decode(ref uvm_reg_data_t data[]); void'(process::self()); super.decode(data); endfunction
  function new(string name=""); super.new(name); endfunction
endclass
task automatic uvm_anchor_reg_uvm_vreg(uvm_vreg h);
    begin uvm_reg_block a0; uvm_mem a1; longint unsigned a2; uvm_reg_addr_t a3; int unsigned a4; h.configure(a0, a1, a2, a3, a4); end
    begin longint unsigned a0; uvm_mem a1; uvm_reg_addr_t a2; int unsigned a3; void'(h.implement(a0, a1, a2, a3)); end
    begin longint unsigned a0; uvm_mem_mam a1; uvm_mem_mam_policy a2; void'(h.allocate(a0, a1, a2)); end
    begin  void'(h.get_region()); end
    begin  h.release_region(); end
    begin uvm_reg_block a0; h.set_parent(a0); end
    begin  h.Xlock_modelX(); end
    begin uvm_vreg_field a0; h.add_field(a0); end
    begin bit a0; h.XatomicX(a0); end
    begin  void'(h.get_full_name()); end
    begin  void'(h.get_parent()); end
    begin  void'(h.get_block()); end
    begin  void'(h.get_memory()); end
    begin  void'(h.get_n_maps()); end
    begin uvm_reg_map a0; void'(h.is_in_map(a0)); end
    begin uvm_reg_map a0[$]; h.get_maps(a0); end
    begin uvm_reg_map a0; void'(h.get_rights(a0)); end
    begin uvm_reg_map a0; void'(h.get_access(a0)); end
    begin  void'(h.get_size()); end
    begin  void'(h.get_n_bytes()); end
    begin  void'(h.get_n_memlocs()); end
    begin  void'(h.get_incr()); end
    begin uvm_vreg_field a0[$]; h.get_fields(a0); end
    begin string a0; void'(h.get_field_by_name(a0)); end
    begin longint unsigned a0; void'(h.get_offset_in_memory(a0)); end
    begin longint unsigned a0; uvm_reg_map a1; void'(h.get_address(a0, a1)); end
    begin longint unsigned a0; uvm_status_e a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; uvm_object a6; string a7; int a8; h.write(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin longint unsigned a0; uvm_status_e a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; uvm_object a6; string a7; int a8; h.read(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin longint unsigned a0; uvm_status_e a1; uvm_reg_data_t a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.poke(a0, a1, a2, a3, a4, a5, a6); end
    begin longint unsigned a0; uvm_status_e a1; uvm_reg_data_t a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.peek(a0, a1, a2, a3, a4, a5, a6); end
    begin string a0; h.reset(a0); end
    begin longint unsigned a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; h.pre_write(a0, a1, a2, a3); end
    begin longint unsigned a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_status_e a4; h.post_write(a0, a1, a2, a3, a4); end
    begin longint unsigned a0; uvm_door_e a1; uvm_reg_map a2; h.pre_read(a0, a1, a2); end
    begin longint unsigned a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_status_e a4; h.post_read(a0, a1, a2, a3, a4); end
    begin uvm_printer a0; h.do_print(a0); end
    begin  void'(h.convert2string()); end
    begin  void'(h.clone()); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_object a0; uvm_comparer a1; void'(h.do_compare(a0, a1)); end
    begin uvm_packer a0; h.do_pack(a0); end
    begin uvm_packer a0; h.do_unpack(a0); end
endtask
task automatic uvm_anchor_reg_uvm_vreg_field(uvm_vreg_field h);
    begin uvm_vreg a0; int unsigned a1; int unsigned a2; h.configure(a0, a1, a2); end
    begin  void'(h.get_full_name()); end
    begin  void'(h.get_parent()); end
    begin  void'(h.get_register()); end
    begin  void'(h.get_lsb_pos_in_register()); end
    begin  void'(h.get_n_bits()); end
    begin uvm_reg_map a0; void'(h.get_access(a0)); end
    begin longint unsigned a0; uvm_status_e a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; uvm_object a6; string a7; int a8; h.write(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin longint unsigned a0; uvm_status_e a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; uvm_object a6; string a7; int a8; h.read(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin longint unsigned a0; uvm_status_e a1; uvm_reg_data_t a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.poke(a0, a1, a2, a3, a4, a5, a6); end
    begin longint unsigned a0; uvm_status_e a1; uvm_reg_data_t a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.peek(a0, a1, a2, a3, a4, a5, a6); end
    begin longint unsigned a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; h.pre_write(a0, a1, a2, a3); end
    begin longint unsigned a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_status_e a4; h.post_write(a0, a1, a2, a3, a4); end
    begin longint unsigned a0; uvm_door_e a1; uvm_reg_map a2; h.pre_read(a0, a1, a2); end
    begin longint unsigned a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_status_e a4; h.post_read(a0, a1, a2, a3, a4); end
    begin uvm_printer a0; h.do_print(a0); end
    begin  void'(h.convert2string()); end
    begin  void'(h.clone()); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_object a0; uvm_comparer a1; void'(h.do_compare(a0, a1)); end
    begin uvm_packer a0; h.do_pack(a0); end
    begin uvm_packer a0; h.do_unpack(a0); end
endtask
task automatic uvm_anchor_reg_uvm_reg_indirect_data(uvm_reg_indirect_data h);
    begin  h.build(); end
    begin uvm_reg a0; uvm_reg a1[]; uvm_reg_block a2; uvm_reg_file a3; h.configure(a0, a1, a2, a3); end
    begin uvm_reg_map a0; h.add_map(a0); end
    begin uvm_reg_item a0; uvm_predict_e a1; uvm_reg_byte_en_t a2; h.do_predict(a0, a1, a2); end
    begin uvm_reg_map a0; void'(h.get_local_map(a0)); end
    begin uvm_reg_field a0; h.add_field(a0); end
    begin uvm_reg_data_t a0; string a1; int a2; h.set(a0, a1, a2); end
    begin string a0; int a1; void'(h.get(a0, a1)); end
    begin string a0; int a1; void'(h.get_indirect_reg(a0, a1)); end
    begin  void'(h.needs_update()); end
    begin uvm_status_e a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_sequence_base a4; int a5; uvm_object a6; string a7; int a8; h.write(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_status_e a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_sequence_base a4; int a5; uvm_object a6; string a7; int a8; h.read(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_status_e a0; uvm_reg_data_t a1; string a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.poke(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_status_e a0; uvm_reg_data_t a1; string a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.peek(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_status_e a0; uvm_door_e a1; uvm_reg_map a2; uvm_sequence_base a3; int a4; uvm_object a5; string a6; int a7; h.update(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin uvm_status_e a0; uvm_check_e a1; uvm_door_e a2; uvm_reg_map a3; uvm_sequence_base a4; int a5; uvm_object a6; string a7; int a8; h.mirror(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
endtask
task automatic uvm_anchor_reg_uvm_mem_region(uvm_mem_region h);
    begin  void'(h.get_start_offset()); end
    begin  void'(h.get_end_offset()); end
    begin  void'(h.get_len()); end
    begin  void'(h.get_n_bytes()); end
    begin  h.release_region(); end
    begin  void'(h.get_memory()); end
    begin  void'(h.get_virtual_registers()); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; int a6; uvm_object a7; string a8; int a9; h.write(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; int a6; uvm_object a7; string a8; int a9; h.read(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2[]; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; int a6; uvm_object a7; string a8; int a9; h.burst_write(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2[]; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; int a6; uvm_object a7; string a8; int a9; h.burst_read(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.poke(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.peek(a0, a1, a2, a3, a4, a5, a6); end
    begin  void'(h.convert2string()); end
endtask
task automatic uvm_anchor_reg_uvm_mem_mam_policy(uvm_mem_mam_policy h);
endtask
task automatic uvm_anchor_reg_uvm_hdl_path_concat(uvm_hdl_path_concat h);
    begin uvm_hdl_path_slice a0[]; h.set(a0); end
    begin uvm_hdl_path_slice a0; h.add_slice(a0); end
    begin string a0; int unsigned a1; int unsigned a2; h.add_path(a0, a1, a2); end
endtask
task automatic uvm_anchor_reg_uvm_reg(uvm_reg h);
    begin uvm_reg_block a0; uvm_reg_file a1; string a2; h.configure(a0, a1, a2); end
    begin uvm_reg_map a0; uvm_reg_addr_t a1; bit a2; h.set_offset(a0, a1, a2); end
    begin uvm_reg_block a0; uvm_reg_file a1; h.set_parent(a0, a1); end
    begin uvm_reg_field a0; h.add_field(a0); end
    begin uvm_reg_map a0; h.add_map(a0); end
    begin  h.Xlock_modelX(); end
    begin  h.Xunlock_modelX(); end
    begin uvm_reg_map a0; h.unregister(a0); end
    begin  void'(h.get_full_name()); end
    begin  void'(h.get_parent()); end
    begin  void'(h.get_block()); end
    begin  void'(h.get_regfile()); end
    begin  void'(h.get_n_maps()); end
    begin uvm_reg_map a0; void'(h.is_in_map(a0)); end
    begin uvm_reg_map a0[$]; h.get_maps(a0); end
    begin uvm_reg_map a0; void'(h.get_local_map(a0)); end
    begin  void'(h.get_default_map()); end
    begin uvm_reg_map a0; void'(h.get_rights(a0)); end
    begin  void'(h.get_n_bits()); end
    begin  void'(h.get_n_bytes()); end
    begin  void'(h.get_max_size()); end
    begin uvm_reg_field a0[$]; h.get_fields(a0); end
    begin string a0; void'(h.get_field_by_name(a0)); end
    begin uvm_reg_map a0; void'(h.Xget_fields_accessX(a0)); end
    begin uvm_reg_map a0; void'(h.get_offset(a0)); end
    begin uvm_reg_map a0; void'(h.get_address(a0)); end
    begin uvm_reg_map a0; uvm_reg_addr_t a1[]; void'(h.get_addresses(a0, a1)); end
    begin string a0; void'(h.get_reg_by_full_name(a0)); end
    begin uvm_reg_data_t a0; string a1; int a2; h.set(a0, a1, a2); end
    begin string a0; int a1; void'(h.get(a0, a1)); end
    begin string a0; int a1; void'(h.get_mirrored_value(a0, a1)); end
    begin  void'(h.needs_update()); end
    begin string a0; h.reset(a0); end
    begin string a0; void'(h.get_reset(a0)); end
    begin string a0; bit a1; void'(h.has_reset(a0, a1)); end
    begin uvm_reg_data_t a0; string a1; h.set_reset(a0, a1); end
    begin uvm_status_e a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_sequence_base a4; int a5; uvm_object a6; string a7; int a8; h.write(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_status_e a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_sequence_base a4; int a5; uvm_object a6; string a7; int a8; h.read(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_status_e a0; uvm_reg_data_t a1; string a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.poke(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_status_e a0; uvm_reg_data_t a1; string a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.peek(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_status_e a0; uvm_door_e a1; uvm_reg_map a2; uvm_sequence_base a3; int a4; uvm_object a5; string a6; int a7; h.update(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin uvm_status_e a0; uvm_check_e a1; uvm_door_e a2; uvm_reg_map a3; uvm_sequence_base a4; int a5; uvm_object a6; string a7; int a8; h.mirror(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_reg_data_t a0; uvm_reg_byte_en_t a1; uvm_predict_e a2; uvm_door_e a3; uvm_reg_map a4; string a5; int a6; void'(h.predict(a0, a1, a2, a3, a4, a5, a6)); end
    begin  void'(h.is_busy()); end
    begin bit a0; h.Xset_busyX(a0); end
    begin uvm_status_e a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_sequence_base a4; int a5; uvm_object a6; string a7; int a8; h.XreadX(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin bit a0; h.XatomicX(a0); end
    begin uvm_reg_item a0; uvm_reg_map_info a1; void'(h.Xcheck_accessX(a0, a1)); end
    begin  void'(h.Xis_locked_by_fieldX()); end
    begin uvm_reg_data_t a0; uvm_reg_data_t a1; uvm_reg_map a2; void'(h.do_check(a0, a1, a2)); end
    begin uvm_reg_item a0; h.do_write(a0); end
    begin uvm_reg_item a0; h.do_read(a0); end
    begin uvm_reg_item a0; uvm_predict_e a1; uvm_reg_byte_en_t a2; h.do_predict(a0, a1, a2); end
    begin uvm_reg_frontdoor a0; uvm_reg_map a1; string a2; int a3; h.set_frontdoor(a0, a1, a2, a3); end
    begin uvm_reg_map a0; void'(h.get_frontdoor(a0)); end
    begin uvm_reg_backdoor a0; string a1; int a2; h.set_backdoor(a0, a1, a2); end
    begin bit a0; void'(h.get_backdoor(a0)); end
    begin string a0; h.clear_hdl_path(a0); end
    begin uvm_hdl_path_slice a0[]; string a1; h.add_hdl_path(a0, a1); end
    begin string a0; int a1; int a2; bit a3; string a4; h.add_hdl_path_slice(a0, a1, a2, a3, a4); end
    begin string a0; void'(h.has_hdl_path(a0)); end
    begin uvm_hdl_path_concat a0[$]; string a1; h.get_hdl_path(a0, a1); end
    begin string a0[$]; h.get_hdl_path_kinds(a0); end
    begin uvm_hdl_path_concat a0[$]; string a1; string a2; h.get_full_hdl_path(a0, a1, a2); end
    begin uvm_reg_item a0; h.backdoor_read(a0); end
    begin uvm_reg_item a0; h.backdoor_write(a0); end
    begin uvm_reg_item a0; void'(h.backdoor_read_func(a0)); end
    begin  h.backdoor_watch(); end
    begin string a0; uvm_reg_cvr_t a1; uvm_object a2; h.include_coverage(a0, a1, a2); end
    begin uvm_reg_cvr_t a0; void'(h.has_coverage(a0)); end
    begin uvm_reg_cvr_t a0; void'(h.set_coverage(a0)); end
    begin uvm_reg_cvr_t a0; void'(h.get_coverage(a0)); end
    begin  h.sample_values(); end
    begin uvm_reg_data_t a0; uvm_reg_data_t a1; bit a2; uvm_reg_map a3; h.XsampleX(a0, a1, a2, a3); end
    begin uvm_reg_item a0; h.pre_write(a0); end
    begin uvm_reg_item a0; h.post_write(a0); end
    begin uvm_reg_item a0; h.pre_read(a0); end
    begin uvm_reg_item a0; h.post_read(a0); end
    begin uvm_printer a0; h.do_print(a0); end
    begin  void'(h.convert2string()); end
    begin  void'(h.clone()); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_object a0; uvm_comparer a1; void'(h.do_compare(a0, a1)); end
    begin uvm_packer a0; h.do_pack(a0); end
    begin uvm_packer a0; h.do_unpack(a0); end
endtask
task automatic uvm_anchor_reg_uvm_reg_field(uvm_reg_field h);
    begin uvm_reg a0; int unsigned a1; int unsigned a2; string a3; bit a4; uvm_reg_data_t a5; bit a6; bit a7; bit a8; h.configure(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin  void'(h.get_full_name()); end
    begin  void'(h.get_parent()); end
    begin  void'(h.get_register()); end
    begin  void'(h.get_lsb_pos()); end
    begin  void'(h.get_n_bits()); end
    begin  void'(h.get_max_size()); end
    begin string a0; void'(h.set_access(a0)); end
    begin bit a0; h.set_rand_mode(a0); end
    begin  void'(h.get_rand_mode()); end
    begin string a0; void'(h.define_access(a0)); end
    begin uvm_reg_map a0; void'(h.get_access(a0)); end
    begin uvm_reg_map a0; void'(h.is_known_access(a0)); end
    begin bit a0; h.set_volatility(a0); end
    begin  void'(h.is_volatile()); end
    begin string a0; void'(h.get_field_by_full_name(a0)); end
    begin uvm_reg_data_t a0; string a1; int a2; h.set(a0, a1, a2); end
    begin string a0; int a1; void'(h.get(a0, a1)); end
    begin string a0; int a1; void'(h.get_mirrored_value(a0, a1)); end
    begin string a0; h.reset(a0); end
    begin string a0; void'(h.get_reset(a0)); end
    begin string a0; bit a1; void'(h.has_reset(a0, a1)); end
    begin uvm_reg_data_t a0; string a1; h.set_reset(a0, a1); end
    begin  void'(h.needs_update()); end
    begin uvm_status_e a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_sequence_base a4; int a5; uvm_object a6; string a7; int a8; h.write(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_status_e a0; uvm_reg_data_t a1; uvm_door_e a2; uvm_reg_map a3; uvm_sequence_base a4; int a5; uvm_object a6; string a7; int a8; h.read(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_status_e a0; uvm_reg_data_t a1; string a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.poke(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_status_e a0; uvm_reg_data_t a1; string a2; uvm_sequence_base a3; uvm_object a4; string a5; int a6; h.peek(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_status_e a0; uvm_check_e a1; uvm_door_e a2; uvm_reg_map a3; uvm_sequence_base a4; int a5; uvm_object a6; string a7; int a8; h.mirror(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_check_e a0; h.set_compare(a0); end
    begin  void'(h.get_compare()); end
    begin uvm_door_e a0; uvm_reg_map a1; void'(h.is_indv_accessible(a0, a1)); end
    begin uvm_reg_data_t a0; uvm_reg_byte_en_t a1; uvm_predict_e a2; uvm_door_e a3; uvm_reg_map a4; string a5; int a6; void'(h.predict(a0, a1, a2, a3, a4, a5, a6)); end
    begin uvm_reg_data_t a0; uvm_reg_data_t a1; uvm_reg_map a2; void'(h.XpredictX(a0, a1, a2)); end
    begin  void'(h.XupdateX()); end
    begin uvm_reg_item a0; uvm_reg_map_info a1; void'(h.Xcheck_accessX(a0, a1)); end
    begin uvm_reg_item a0; h.do_write(a0); end
    begin uvm_reg_item a0; h.do_read(a0); end
    begin uvm_reg_item a0; uvm_predict_e a1; uvm_reg_byte_en_t a2; h.do_predict(a0, a1, a2); end
    begin uvm_reg_item a0; h.pre_write(a0); end
    begin uvm_reg_item a0; h.post_write(a0); end
    begin uvm_reg_item a0; h.pre_read(a0); end
    begin uvm_reg_item a0; h.post_read(a0); end
    begin uvm_printer a0; h.do_print(a0); end
    begin  void'(h.convert2string()); end
    begin  void'(h.clone()); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_object a0; uvm_comparer a1; void'(h.do_compare(a0, a1)); end
    begin uvm_packer a0; h.do_pack(a0); end
    begin uvm_packer a0; h.do_unpack(a0); end
endtask
task automatic uvm_anchor_reg_uvm_reg_block(uvm_reg_block h);
    begin uvm_reg_block a0; string a1; h.configure(a0, a1); end
    begin string a0; uvm_reg_addr_t a1; int unsigned a2; uvm_endianness_e a3; bit a4; void'(h.create_map(a0, a1, a2, a3, a4)); end
    begin uvm_reg_map a0; h.set_default_map(a0); end
    begin  void'(h.get_default_map()); end
    begin uvm_reg_block a0; h.set_parent(a0); end
    begin uvm_reg_block a0; h.add_block(a0); end
    begin uvm_reg_map a0; h.add_map(a0); end
    begin uvm_reg a0; h.add_reg(a0); end
    begin uvm_vreg a0; h.add_vreg(a0); end
    begin uvm_mem a0; h.add_mem(a0); end
    begin  h.lock_model(); end
    begin  h.unlock_model(); end
    begin  h.wait_for_lock(); end
    begin  void'(h.is_locked()); end
    begin  void'(h.get_full_name()); end
    begin  void'(h.get_parent()); end
    begin uvm_reg_block a0[$]; h.get_root_blocks(a0); end
    begin string a0; uvm_reg_block a1[$]; uvm_reg_block a2; uvm_object a3; void'(h.find_blocks(a0, a1, a2, a3)); end
    begin string a0; uvm_reg_block a1; uvm_object a2; void'(h.find_block(a0, a1, a2)); end
    begin uvm_reg_block a0[$]; uvm_hier_e a1; h.get_blocks(a0, a1); end
    begin uvm_reg_map a0[$]; h.get_maps(a0); end
    begin uvm_reg a0[$]; uvm_hier_e a1; h.get_registers(a0, a1); end
    begin uvm_reg_field a0[$]; uvm_hier_e a1; h.get_fields(a0, a1); end
    begin uvm_mem a0[$]; uvm_hier_e a1; h.get_memories(a0, a1); end
    begin uvm_vreg a0[$]; uvm_hier_e a1; h.get_virtual_registers(a0, a1); end
    begin uvm_vreg_field a0[$]; uvm_hier_e a1; h.get_virtual_fields(a0, a1); end
    begin string a0; void'(h.get_block_by_name(a0)); end
    begin string a0; void'(h.get_block_by_full_name(a0)); end
    begin string a0; void'(h.get_map_by_name(a0)); end
    begin string a0; void'(h.get_reg_by_name(a0)); end
    begin string a0; void'(h.get_field_by_name(a0)); end
    begin string a0; void'(h.get_mem_by_name(a0)); end
    begin string a0; void'(h.get_vreg_by_name(a0)); end
    begin string a0; void'(h.get_vfield_by_name(a0)); end
    begin uvm_reg_cvr_t a0; void'(h.has_coverage(a0)); end
    begin uvm_reg_cvr_t a0; void'(h.set_coverage(a0)); end
    begin uvm_reg_cvr_t a0; void'(h.get_coverage(a0)); end
    begin  h.sample_values(); end
    begin uvm_reg_addr_t a0; bit a1; uvm_reg_map a2; h.XsampleX(a0, a1, a2); end
    begin  void'(h.get_default_door()); end
    begin uvm_door_e a0; h.set_default_door(a0); end
    begin  void'(h.get_default_path()); end
    begin string a0; h.reset(a0); end
    begin  void'(h.needs_update()); end
    begin uvm_status_e a0; uvm_door_e a1; uvm_sequence_base a2; int a3; uvm_object a4; string a5; int a6; h.update(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_status_e a0; uvm_check_e a1; uvm_door_e a2; uvm_sequence_base a3; int a4; uvm_object a5; string a6; int a7; h.mirror(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin uvm_status_e a0; string a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; int a6; uvm_object a7; string a8; int a9; h.write_reg_by_name(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_status_e a0; string a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; int a6; uvm_object a7; string a8; int a9; h.read_reg_by_name(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_status_e a0; string a1; uvm_reg_addr_t a2; uvm_reg_data_t a3; uvm_door_e a4; uvm_reg_map a5; uvm_sequence_base a6; int a7; uvm_object a8; string a9; int a10; h.write_mem_by_name(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9, a10); end
    begin uvm_status_e a0; string a1; uvm_reg_addr_t a2; uvm_reg_data_t a3; uvm_door_e a4; uvm_reg_map a5; uvm_sequence_base a6; int a7; uvm_object a8; string a9; int a10; h.read_mem_by_name(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9, a10); end
    begin string a0; h.readmemh(a0); end
    begin string a0; h.writememh(a0); end
    begin bit a0; void'(h.get_backdoor(a0)); end
    begin uvm_reg_backdoor a0; string a1; int a2; h.set_backdoor(a0, a1, a2); end
    begin string a0; h.clear_hdl_path(a0); end
    begin string a0; string a1; h.add_hdl_path(a0, a1); end
    begin string a0; void'(h.has_hdl_path(a0)); end
    begin string a0[$]; string a1; h.get_hdl_path(a0, a1); end
    begin string a0[$]; string a1; string a2; h.get_full_hdl_path(a0, a1, a2); end
    begin string a0; h.set_default_hdl_path(a0); end
    begin  void'(h.get_default_hdl_path()); end
    begin string a0; string a1; h.set_hdl_path_root(a0, a1); end
    begin string a0; void'(h.is_hdl_path_root(a0)); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_object a0; uvm_comparer a1; void'(h.do_compare(a0, a1)); end
    begin uvm_packer a0; h.do_pack(a0); end
    begin uvm_packer a0; h.do_unpack(a0); end
    begin  void'(h.convert2string()); end
    begin  void'(h.clone()); end
    begin bit a0; h.set_lock(a0); end
    begin uvm_reg_map a0; h.unregister(a0); end
    begin bit a0; h.set_reg_lookup_cache(a0); end
    begin  void'(h.is_reg_lookup_cache_enable()); end
endtask
task automatic uvm_anchor_reg_uvm_reg_map(uvm_reg_map h);
    begin  h.Xinit_address_mapX(); end
    begin  void'(h.backdoor()); end
    begin uvm_reg_block a0; uvm_reg_addr_t a1; int unsigned a2; uvm_endianness_e a3; bit a4; h.configure(a0, a1, a2, a3, a4); end
    begin uvm_reg a0; uvm_reg_addr_t a1; string a2; bit a3; uvm_reg_frontdoor a4; h.add_reg(a0, a1, a2, a3, a4); end
    begin uvm_mem a0; uvm_reg_addr_t a1; string a2; bit a3; uvm_reg_frontdoor a4; h.add_mem(a0, a1, a2, a3, a4); end
    begin uvm_reg_map a0; uvm_reg_addr_t a1; h.add_submap(a0, a1); end
    begin uvm_sequencer_base a0; uvm_reg_adapter a1; h.set_sequencer(a0, a1); end
    begin uvm_reg_map a0; uvm_reg_addr_t a1; h.set_submap_offset(a0, a1); end
    begin uvm_reg_map a0; void'(h.get_submap_offset(a0)); end
    begin uvm_reg_addr_t a0; h.set_base_addr(a0); end
    begin string a0; h.reset(a0); end
    begin uvm_reg_map a0; uvm_reg_addr_t a1; h.add_parent_map(a0, a1); end
    begin  h.Xverify_map_configX(); end
    begin  void'(h.get_full_name()); end
    begin  void'(h.get_root_map()); end
    begin  void'(h.get_parent()); end
    begin  void'(h.get_parent_map()); end
    begin uvm_hier_e a0; void'(h.get_base_addr(a0)); end
    begin uvm_hier_e a0; void'(h.get_n_bytes(a0)); end
    begin  void'(h.get_addr_unit_bytes()); end
    begin uvm_hier_e a0; void'(h.get_endian(a0)); end
    begin uvm_hier_e a0; void'(h.get_sequencer(a0)); end
    begin uvm_hier_e a0; void'(h.get_adapter(a0)); end
    begin uvm_reg_map a0[$]; uvm_hier_e a1; h.get_submaps(a0, a1); end
    begin uvm_reg a0[$]; uvm_hier_e a1; h.get_registers(a0, a1); end
    begin uvm_reg_field a0[$]; uvm_hier_e a1; h.get_fields(a0, a1); end
    begin uvm_mem a0[$]; uvm_hier_e a1; h.get_memories(a0, a1); end
    begin uvm_vreg a0[$]; uvm_hier_e a1; h.get_virtual_registers(a0, a1); end
    begin uvm_vreg_field a0[$]; uvm_hier_e a1; h.get_virtual_fields(a0, a1); end
    begin uvm_reg a0; bit a1; void'(h.get_reg_map_info(a0, a1)); end
    begin uvm_mem a0; bit a1; void'(h.get_mem_map_info(a0, a1)); end
    begin  void'(h.get_size()); end
    begin uvm_reg_addr_t a0; uvm_reg_addr_t a1; int unsigned a2; uvm_reg_addr_t a3[]; void'(h.get_physical_addresses(a0, a1, a2, a3)); end
    begin uvm_reg_addr_t a0; bit a1; void'(h.get_reg_by_offset(a0, a1)); end
    begin uvm_reg_addr_t a0; void'(h.get_mem_by_offset(a0)); end
    begin bit a0; h.set_auto_predict(a0); end
    begin  void'(h.get_auto_predict()); end
    begin bit a0; h.set_check_on_read(a0); end
    begin  void'(h.get_check_on_read()); end
    begin uvm_reg_item a0; uvm_sequencer_base a1; uvm_reg_adapter a2; h.do_bus_write(a0, a1, a2); end
    begin uvm_reg_item a0; uvm_sequencer_base a1; uvm_reg_adapter a2; h.do_bus_read(a0, a1, a2); end
    begin uvm_reg_item a0; h.do_write(a0); end
    begin uvm_reg_item a0; h.do_read(a0); end
    begin uvm_reg_item a0; uvm_reg_map_info a1; int a2; int a3; int a4; h.Xget_bus_infoX(a0, a1, a2, a3, a4); end
    begin  void'(h.convert2string()); end
    begin  void'(h.clone()); end
    begin uvm_printer a0; h.do_print(a0); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_reg_transaction_order_policy a0; h.set_transaction_order_policy(a0); end
    begin  void'(h.get_transaction_order_policy()); end
    begin uvm_reg_addr_t a0; uvm_reg_addr_t a1; int unsigned a2; uvm_reg_addr_t a3[]; uvm_reg_map a4; int unsigned a5; uvm_mem a6; void'(h.get_physical_addresses_to_map(a0, a1, a2, a3, a4, a5, a6)); end
    begin uvm_reg_bus_op a0[$]; uvm_reg_item a1; uvm_reg_adapter a2; uvm_sequencer_base a3; h.perform_accesses(a0, a1, a2, a3); end
    begin uvm_reg_item a0; uvm_sequencer_base a1; uvm_reg_adapter a2; h.do_bus_access(a0, a1, a2); end
    begin  h.unregister(); end
    begin string a0; void'(h.clone_and_update(a0)); end
endtask
task automatic uvm_anchor_reg_uvm_mem(uvm_mem h);
    begin uvm_reg_block a0; string a1; h.configure(a0, a1); end
    begin uvm_reg_map a0; uvm_reg_addr_t a1; bit a2; h.set_offset(a0, a1, a2); end
    begin uvm_reg_block a0; h.set_parent(a0); end
    begin uvm_reg_map a0; h.add_map(a0); end
    begin  h.Xlock_modelX(); end
    begin uvm_vreg a0; h.Xadd_vregX(a0); end
    begin uvm_vreg a0; h.Xdelete_vregX(a0); end
    begin  void'(h.get_full_name()); end
    begin  void'(h.get_parent()); end
    begin  void'(h.get_block()); end
    begin  void'(h.get_n_maps()); end
    begin uvm_reg_map a0; void'(h.is_in_map(a0)); end
    begin uvm_reg_map a0[$]; h.get_maps(a0); end
    begin uvm_reg_map a0; void'(h.get_local_map(a0)); end
    begin  void'(h.get_default_map()); end
    begin uvm_reg_map a0; void'(h.get_rights(a0)); end
    begin uvm_reg_map a0; void'(h.get_access(a0)); end
    begin  void'(h.get_size()); end
    begin  void'(h.get_n_bytes()); end
    begin  void'(h.get_n_bits()); end
    begin  void'(h.get_max_size()); end
    begin uvm_vreg a0[$]; h.get_virtual_registers(a0); end
    begin uvm_vreg_field a0[$]; h.get_virtual_fields(a0); end
    begin string a0; void'(h.get_vreg_by_name(a0)); end
    begin string a0; void'(h.get_vfield_by_name(a0)); end
    begin uvm_reg_addr_t a0; uvm_reg_map a1; void'(h.get_vreg_by_offset(a0, a1)); end
    begin uvm_reg_addr_t a0; uvm_reg_map a1; void'(h.get_offset(a0, a1)); end
    begin uvm_reg_addr_t a0; uvm_reg_map a1; void'(h.get_address(a0, a1)); end
    begin uvm_reg_addr_t a0; uvm_reg_map a1; uvm_reg_addr_t a2[]; void'(h.get_addresses(a0, a1, a2)); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; int a6; uvm_object a7; string a8; int a9; h.write(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; int a6; uvm_object a7; string a8; int a9; h.read(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2[]; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; int a6; uvm_object a7; string a8; int a9; h.burst_write(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2[]; uvm_door_e a3; uvm_reg_map a4; uvm_sequence_base a5; int a6; uvm_object a7; string a8; int a9; h.burst_read(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2; string a3; uvm_sequence_base a4; uvm_object a5; string a6; int a7; h.poke(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin uvm_status_e a0; uvm_reg_addr_t a1; uvm_reg_data_t a2; string a3; uvm_sequence_base a4; uvm_object a5; string a6; int a7; h.peek(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin uvm_reg_item a0; h.do_write(a0); end
    begin uvm_reg_item a0; h.do_read(a0); end
    begin uvm_reg_frontdoor a0; uvm_reg_map a1; string a2; int a3; h.set_frontdoor(a0, a1, a2, a3); end
    begin uvm_reg_map a0; void'(h.get_frontdoor(a0)); end
    begin uvm_reg_backdoor a0; string a1; int a2; h.set_backdoor(a0, a1, a2); end
    begin bit a0; void'(h.get_backdoor(a0)); end
    begin string a0; h.clear_hdl_path(a0); end
    begin uvm_hdl_path_slice a0[]; string a1; h.add_hdl_path(a0, a1); end
    begin string a0; int a1; int a2; bit a3; string a4; h.add_hdl_path_slice(a0, a1, a2, a3, a4); end
    begin string a0; void'(h.has_hdl_path(a0)); end
    begin uvm_hdl_path_concat a0[$]; string a1; h.get_hdl_path(a0, a1); end
    begin uvm_hdl_path_concat a0[$]; string a1; string a2; h.get_full_hdl_path(a0, a1, a2); end
    begin string a0[$]; h.get_hdl_path_kinds(a0); end
    begin uvm_reg_item a0; h.backdoor_write(a0); end
    begin uvm_reg_item a0; void'(h.backdoor_read_func(a0)); end
    begin uvm_reg_item a0; h.pre_write(a0); end
    begin uvm_reg_item a0; h.post_write(a0); end
    begin uvm_reg_item a0; h.pre_read(a0); end
    begin uvm_reg_item a0; h.post_read(a0); end
    begin uvm_reg_cvr_t a0; void'(h.has_coverage(a0)); end
    begin uvm_reg_cvr_t a0; void'(h.set_coverage(a0)); end
    begin uvm_reg_cvr_t a0; void'(h.get_coverage(a0)); end
    begin uvm_reg_addr_t a0; bit a1; uvm_reg_map a2; h.XsampleX(a0, a1, a2); end
    begin uvm_printer a0; h.do_print(a0); end
    begin  void'(h.convert2string()); end
    begin  void'(h.clone()); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_object a0; uvm_comparer a1; void'(h.do_compare(a0, a1)); end
    begin uvm_packer a0; h.do_pack(a0); end
    begin uvm_packer a0; h.do_unpack(a0); end
endtask
task automatic uvm_anchor_reg_uvm_reg_file(uvm_reg_file h);
    begin uvm_reg_block a0; uvm_reg_file a1; string a2; h.configure(a0, a1, a2); end
    begin  void'(h.get_full_name()); end
    begin  void'(h.get_parent()); end
    begin  void'(h.get_block()); end
    begin  void'(h.get_regfile()); end
    begin string a0; h.clear_hdl_path(a0); end
    begin string a0; string a1; h.add_hdl_path(a0, a1); end
    begin string a0; void'(h.has_hdl_path(a0)); end
    begin string a0[$]; string a1; h.get_hdl_path(a0, a1); end
    begin string a0[$]; string a1; string a2; h.get_full_hdl_path(a0, a1, a2); end
    begin string a0; h.set_default_hdl_path(a0); end
    begin  void'(h.get_default_hdl_path()); end
    begin uvm_printer a0; h.do_print(a0); end
    begin  void'(h.convert2string()); end
    begin  void'(h.clone()); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_object a0; uvm_comparer a1; void'(h.do_compare(a0, a1)); end
    begin uvm_packer a0; h.do_pack(a0); end
    begin uvm_packer a0; h.do_unpack(a0); end
endtask
task automatic uvm_anchor_reg_uvm_reg_fifo(uvm_reg_fifo h);
    begin  h.build(); end
    begin uvm_check_e a0; h.set_compare(a0); end
    begin  void'(h.size()); end
    begin  void'(h.capacity()); end
    begin uvm_reg_data_t a0; string a1; int a2; h.set(a0, a1, a2); end
    begin uvm_status_e a0; uvm_door_e a1; uvm_reg_map a2; uvm_sequence_base a3; int a4; uvm_object a5; string a6; int a7; h.update(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin string a0; int a1; void'(h.get(a0, a1)); end
    begin uvm_reg_item a0; uvm_predict_e a1; uvm_reg_byte_en_t a2; h.do_predict(a0, a1, a2); end
    begin uvm_reg_item a0; h.pre_write(a0); end
    begin uvm_reg_item a0; h.pre_read(a0); end
endtask
task automatic uvm_anchor_reg_uvm_reg_item(uvm_reg_item h);
    begin  void'(h.convert2string()); end
    begin uvm_object a0; h.do_copy(a0); end
    begin uvm_elem_kind_e a0; h.set_element_kind(a0); end
    begin  void'(h.get_element_kind()); end
    begin uvm_object a0; h.set_element(a0); end
    begin  void'(h.get_element()); end
    begin uvm_access_e a0; h.set_kind(a0); end
    begin  void'(h.get_kind()); end
    begin uvm_reg_data_t a0; int unsigned a1; h.set_value(a0, a1); end
    begin int unsigned a0; void'(h.get_value(a0)); end
    begin int unsigned a0; h.set_value_size(a0); end
    begin  void'(h.get_value_size()); end
    begin uvm_reg_data_t a0[]; h.set_value_array(a0); end
    begin uvm_reg_data_t a0[]; h.get_value_array(a0); end
    begin uvm_reg_addr_t a0; h.set_offset(a0); end
    begin  void'(h.get_offset()); end
    begin uvm_status_e a0; h.set_status(a0); end
    begin  void'(h.get_status()); end
    begin uvm_reg_map a0; h.set_local_map(a0); end
    begin  void'(h.get_local_map()); end
    begin uvm_reg_map a0; h.set_map(a0); end
    begin  void'(h.get_map()); end
    begin uvm_door_e a0; h.set_door(a0); end
    begin  void'(h.get_door()); end
    begin uvm_sequence_base a0; h.set_parent_sequence(a0); end
    begin  void'(h.get_parent_sequence()); end
    begin int a0; h.set_priority(a0); end
    begin  void'(h.get_priority()); end
    begin uvm_object a0; h.set_extension(a0); end
    begin  void'(h.get_extension()); end
    begin string a0; h.set_bd_kind(a0); end
    begin  void'(h.get_bd_kind()); end
    begin string a0; h.set_fname(a0); end
    begin  void'(h.get_fname()); end
    begin int a0; h.set_line(a0); end
    begin  void'(h.get_line()); end
endtask
task automatic uvm_anchor_reg_uvm_reg_adapter(uvm_reg_adapter h);
    begin uvm_reg_bus_op a0; void'(h.reg2bus(a0)); end
    begin uvm_sequence_item a0; uvm_reg_bus_op a1; h.bus2reg(a0, a1); end
    begin  void'(h.get_item()); end
endtask
task automatic uvm_anchor_reg_uvm_reg_sequence(uvm_reg_sequence h);
    begin  h.body(); end
    begin uvm_reg_item a0; h.do_reg_item(a0); end
    begin uvm_reg a0; uvm_status_e a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; int a5; uvm_object a6; string a7; int a8; h.write_reg(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_reg a0; uvm_status_e a1; uvm_reg_data_t a2; uvm_door_e a3; uvm_reg_map a4; int a5; uvm_object a6; string a7; int a8; h.read_reg(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_reg a0; uvm_status_e a1; uvm_reg_data_t a2; string a3; uvm_object a4; string a5; int a6; h.poke_reg(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_reg a0; uvm_status_e a1; uvm_reg_data_t a2; string a3; uvm_object a4; string a5; int a6; h.peek_reg(a0, a1, a2, a3, a4, a5, a6); end
    begin uvm_reg a0; uvm_status_e a1; uvm_door_e a2; uvm_reg_map a3; int a4; uvm_object a5; string a6; int a7; h.update_reg(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin uvm_reg a0; uvm_status_e a1; uvm_check_e a2; uvm_door_e a3; uvm_reg_map a4; int a5; uvm_object a6; string a7; int a8; h.mirror_reg(a0, a1, a2, a3, a4, a5, a6, a7, a8); end
    begin uvm_mem a0; uvm_status_e a1; uvm_reg_addr_t a2; uvm_reg_data_t a3; uvm_door_e a4; uvm_reg_map a5; int a6; uvm_object a7; string a8; int a9; h.write_mem(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_mem a0; uvm_status_e a1; uvm_reg_addr_t a2; uvm_reg_data_t a3; uvm_door_e a4; uvm_reg_map a5; int a6; uvm_object a7; string a8; int a9; h.read_mem(a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); end
    begin uvm_mem a0; uvm_status_e a1; uvm_reg_addr_t a2; uvm_reg_data_t a3; string a4; uvm_object a5; string a6; int a7; h.poke_mem(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin uvm_mem a0; uvm_status_e a1; uvm_reg_addr_t a2; uvm_reg_data_t a3; string a4; uvm_object a5; string a6; int a7; h.peek_mem(a0, a1, a2, a3, a4, a5, a6, a7); end
    begin uvm_sequence_item a0; h.put_response(a0); end
endtask
task automatic uvm_anchor_reg_uvm_reg_backdoor(uvm_reg_backdoor h);
    begin uvm_reg_item a0; h.write(a0); end
    begin uvm_reg_item a0; h.read(a0); end
    begin uvm_reg_item a0; h.read_func(a0); end
    begin uvm_reg_field a0; void'(h.is_auto_updated(a0)); end
    begin uvm_object a0; h.wait_for_change(a0); end
    begin uvm_object a0; h.start_update_thread(a0); end
    begin uvm_object a0; h.kill_update_thread(a0); end
    begin  void'(h.has_update_threads()); end
    begin uvm_reg_item a0; h.pre_read(a0); end
    begin uvm_reg_item a0; h.post_read(a0); end
    begin uvm_reg_item a0; h.pre_write(a0); end
    begin uvm_reg_item a0; h.post_write(a0); end
endtask
task automatic uvm_anchor_reg_uvm_reg_frontdoor(uvm_reg_frontdoor h);
    begin  h.atomic_lock(); end
    begin  h.atomic_unlock(); end
    begin uvm_sequencer_base a0; uvm_sequence_base a1; int a2; bit a3; h.start(a0, a1, a2, a3); end
endtask
task automatic uvm_anchor_reg_uvm_mem_mam(uvm_mem_mam h);
    begin uvm_mem_mam_cfg a0; void'(h.reconfigure(a0)); end
    begin uvm_reg_addr_t a0; int unsigned a1; string a2; int a3; void'(h.reserve_region(a0, a1, a2, a3)); end
    begin int unsigned a0; uvm_mem_mam_policy a1; string a2; int a3; void'(h.request_region(a0, a1, a2, a3)); end
    begin uvm_mem_region a0; h.release_region(a0); end
    begin  h.release_all_regions(); end
    begin  void'(h.convert2string()); end
    begin bit a0; void'(h.for_each(a0)); end
    begin  void'(h.get_memory()); end
endtask
task automatic uvm_anchor_reg_uvm_reg_cbs(uvm_reg_cbs h);
    begin uvm_reg_item a0; h.pre_write(a0); end
    begin uvm_reg_item a0; h.post_write(a0); end
    begin uvm_reg_item a0; h.pre_read(a0); end
    begin uvm_reg_item a0; h.post_read(a0); end
    begin uvm_reg_field a0; uvm_reg_data_t a1; uvm_reg_data_t a2; uvm_predict_e a3; uvm_door_e a4; uvm_reg_map a5; h.post_predict(a0, a1, a2, a3, a4, a5); end
    begin uvm_reg_data_t a0[]; h.encode(a0); end
    begin uvm_reg_data_t a0[]; h.decode(a0); end
endtask
task automatic uvm_anchor_reg(); uvm_anchor_reg_uvm_vreg(null); uvm_anchor_reg_uvm_vreg_field(null); uvm_anchor_reg_uvm_reg_indirect_data(null); uvm_anchor_reg_uvm_mem_region(null); uvm_anchor_reg_uvm_mem_mam_policy(null); uvm_anchor_reg_uvm_hdl_path_concat(null); uvm_anchor_reg_uvm_reg(null); uvm_anchor_reg_uvm_reg_field(null); uvm_anchor_reg_uvm_reg_block(null); uvm_anchor_reg_uvm_reg_map(null); uvm_anchor_reg_uvm_mem(null); uvm_anchor_reg_uvm_reg_file(null); uvm_anchor_reg_uvm_reg_fifo(null); uvm_anchor_reg_uvm_reg_item(null); uvm_anchor_reg_uvm_reg_adapter(null); uvm_anchor_reg_uvm_reg_sequence(null); uvm_anchor_reg_uvm_reg_backdoor(null); uvm_anchor_reg_uvm_reg_frontdoor(null); uvm_anchor_reg_uvm_mem_mam(null); uvm_anchor_reg_uvm_reg_cbs(null); endtask
`endif
class uvm_anchor_fields extends uvm_sequence_item;
  bit [7:0] f_i; uvm_object f_o; string f_s; real f_r; event f_ev; typedef enum bit [1:0] {A0, A1, A2} en_t; en_t f_e; bit [7:0] f_array_int[]; uvm_object f_array_object[]; string f_array_string[]; real f_array_real[]; en_t f_array_enum[]; bit [7:0] f_sarray_int[2]; uvm_object f_sarray_object[2]; string f_sarray_string[2]; real f_sarray_real[2]; en_t f_sarray_enum[2]; bit [7:0] f_queue_int[$]; uvm_object f_queue_object[$]; string f_queue_string[$]; real f_queue_real[$]; en_t f_queue_enum[$]; string f_aa_string_int[int]; string f_aa_string_string[string]; uvm_object f_aa_object_int[int]; uvm_object f_aa_object_string[string]; int f_aa_int_string[string]; int f_aa_int_int[int]; int f_aa_int_int_unsigned[int unsigned]; int f_aa_int_integer[integer]; int f_aa_int_byte[byte]; int f_aa_int_byte_unsigned[byte unsigned]; int f_aa_int_shortint[shortint]; int f_aa_int_shortint_unsigned[shortint unsigned]; int f_aa_int_longint[longint]; int f_aa_int_longint_unsigned[longint unsigned]; int f_aa_ek[en_t]; int f_aa_k[bit [3:0]];
  `uvm_object_utils_begin(uvm_anchor_fields)
    `uvm_field_int(f_i, UVM_DEFAULT)
    `uvm_field_object(f_o, UVM_DEFAULT)
    `uvm_field_string(f_s, UVM_DEFAULT)
    `uvm_field_real(f_r, UVM_DEFAULT)
    `uvm_field_event(f_ev, UVM_DEFAULT)
    `uvm_field_enum(en_t, f_e, UVM_DEFAULT)
    `uvm_field_array_int(f_array_int, UVM_DEFAULT)
    `uvm_field_array_object(f_array_object, UVM_DEFAULT)
    `uvm_field_array_string(f_array_string, UVM_DEFAULT)
    `uvm_field_array_real(f_array_real, UVM_DEFAULT)
    `uvm_field_array_enum(en_t, f_array_enum, UVM_DEFAULT)
    `uvm_field_sarray_int(f_sarray_int, UVM_DEFAULT)
    `uvm_field_sarray_object(f_sarray_object, UVM_DEFAULT)
    `uvm_field_sarray_string(f_sarray_string, UVM_DEFAULT)
    `uvm_field_sarray_real(f_sarray_real, UVM_DEFAULT)
    `uvm_field_sarray_enum(en_t, f_sarray_enum, UVM_DEFAULT)
    `uvm_field_queue_int(f_queue_int, UVM_DEFAULT)
    `uvm_field_queue_object(f_queue_object, UVM_DEFAULT)
    `uvm_field_queue_string(f_queue_string, UVM_DEFAULT)
    `uvm_field_queue_real(f_queue_real, UVM_DEFAULT)
    `uvm_field_queue_enum(en_t, f_queue_enum, UVM_DEFAULT)
    `uvm_field_aa_string_int(f_aa_string_int, UVM_DEFAULT)
    `uvm_field_aa_string_string(f_aa_string_string, UVM_DEFAULT)
    `uvm_field_aa_object_int(f_aa_object_int, UVM_DEFAULT)
    `uvm_field_aa_object_string(f_aa_object_string, UVM_DEFAULT)
    `uvm_field_aa_int_string(f_aa_int_string, UVM_DEFAULT)
    `uvm_field_aa_int_int(f_aa_int_int, UVM_DEFAULT)
    `uvm_field_aa_int_int_unsigned(f_aa_int_int_unsigned, UVM_DEFAULT)
    `uvm_field_aa_int_integer(f_aa_int_integer, UVM_DEFAULT)
    `uvm_field_aa_int_byte(f_aa_int_byte, UVM_DEFAULT)
    `uvm_field_aa_int_byte_unsigned(f_aa_int_byte_unsigned, UVM_DEFAULT)
    `uvm_field_aa_int_shortint(f_aa_int_shortint, UVM_DEFAULT)
    `uvm_field_aa_int_shortint_unsigned(f_aa_int_shortint_unsigned, UVM_DEFAULT)
    `uvm_field_aa_int_longint(f_aa_int_longint, UVM_DEFAULT)
    `uvm_field_aa_int_longint_unsigned(f_aa_int_longint_unsigned, UVM_DEFAULT)
    `uvm_field_aa_int_enumkey(en_t, f_aa_ek, UVM_DEFAULT)
    `uvm_field_aa_int_key(bit [3:0], f_aa_k, UVM_DEFAULT)
  `uvm_object_utils_end
  function new(string name=""); super.new(name); endfunction
endclass
class uvm_anchor_lib extends uvm_sequence_library #(uvm_anchor_item);
  `uvm_object_utils(uvm_anchor_lib) `uvm_sequence_library_utils(uvm_anchor_lib)
  function new(string name=""); super.new(name); init_sequence_library(); endfunction
endclass
class uvm_anchor_lib0 extends uvm_sequence_library;
  `uvm_object_utils(uvm_anchor_lib0) `uvm_sequence_library_utils(uvm_anchor_lib0)
  function new(string name=""); super.new(name); init_sequence_library(); endfunction
endclass
class uvm_anchor_pseq extends uvm_sequence #(uvm_anchor_item);
  `uvm_object_utils(uvm_anchor_pseq) `uvm_declare_p_sequencer(uvm_anchor_sequencer)
  function new(string name=""); super.new(name); endfunction
  task body(); `uvm_do(req) `uvm_create(req) `uvm_send(req) `uvm_rand_send(req) `uvm_do_on(req, p_sequencer) `uvm_do_pri(req, 1) endtask
endclass
class uvm_anchor_rdb #(type T=int);
  static function void go();
    T v; uvm_object a; uvm_resource#(T) h;
    void'(uvm_resource_db#(T)::read_by_name("s", "n", v, a)); void'(uvm_resource_db#(T)::read_by_type("s", v, a));
    void'(uvm_resource_db#(T)::write_by_name("s", "n", v, a)); void'(uvm_resource_db#(T)::write_by_type("s", v, a));
    uvm_resource_db#(T)::set("s", "n", v, a); h = uvm_resource_db#(T)::set_default("s", "n"); uvm_resource_db#(T)::set_anonymous("s", v, a);
    uvm_resource_db#(T)::set_override("s", "n", v, a); uvm_resource_db#(T)::set_override_type("s", "n", v, a); uvm_resource_db#(T)::set_override_name("s", "n", v, a);
    h = uvm_resource_db#(T)::get_by_name("s", "n"); h = uvm_resource_db#(T)::get_by_type("s"); uvm_resource_db#(T)::dump();
    void'(uvm_config_db#(T)::get(null, "", "x", v)); uvm_config_db#(T)::set(null, "", "x", v); void'(uvm_config_db#(T)::exists(null, "", "x"));
  endfunction
endclass
function automatic bit uvm_anchor_use();
  if ($test$plusargs("uvm_anchor_never")) begin
    automatic uvm_anchor_comp c = new("c", null); automatic uvm_anchor_item i = new; automatic uvm_anchor_seq s = new;
    automatic uvm_anchor_driver d = new("d", c); automatic uvm_anchor_sequencer q = new("q", c); automatic uvm_anchor_monitor m = new("m", c);
    automatic uvm_anchor_agent a = new("a", c); automatic uvm_anchor_env e = new("e", c); automatic uvm_anchor_test t = new("t", c);
    automatic uvm_anchor_scoreboard b = new("b", c); automatic uvm_anchor_catcher k = new; automatic uvm_anchor_cov g = new;
    automatic uvm_table_printer p = uvm_table_printer::get_default(); automatic uvm_phase ph; int x; byte unsigned FB[]; string str; uvm_object o;
    g.cg.sample(); uvm_report_cb::add(null, k); fork s.go(); uvm_anchor_api(); join_none
`ifndef UVM_NO_REG
    begin automatic uvm_anchor_r r=new; automatic uvm_anchor_b b=new; automatic uvm_anchor_ad ad=new; automatic uvm_anchor_cb cb=new; automatic uvm_reg_predictor#(uvm_sequence_item) pr=new("p",c);
      automatic uvm_reg_field f=uvm_reg_field::type_id::create("f"); void'(r.randomize()); void'(b.randomize()); uvm_reg_cb::add(r,cb); uvm_reg_field_cb::add(f,cb); fork uvm_anchor_reg(); join_none end
`endif
    d.seq_item_port.connect(q.seq_item_export); ph.raise_objection(c, "x", 1); ph.drop_objection(c, "x", 1); ph.phase_done.set_drain_time(c, 10);
    uvm_anchor_comp::type_id::set_inst_override(uvm_anchor_comp::get_type(),"x"); uvm_anchor_comp::type_id::set_type_override(uvm_anchor_comp::get_type()); void'(uvm_anchor_comp::type_id::set_type_alias("y")); uvm_anchor_item::type_id::set_inst_override(uvm_anchor_item::get_type(),"x"); uvm_anchor_item::type_id::set_type_override(uvm_anchor_item::get_type()); void'(uvm_anchor_item::type_id::set_type_alias("y")); uvm_top.print_topology(); uvm_top.set_timeout(1); c.set_report_verbosity_level_hier(1); i.print(); str = i.sprint(p); i.copy(i); void'(i.compare(i)); o = i.clone();
    uvm_config_db#(int)::set(null, "*", "x", 1); void'(uvm_config_db#(int)::get(null, "", "x", x));
    begin automatic uvm_anchor_fields f=new; f.print(); f.copy(f); void'(f.compare(f)); void'(f.pack_bytes(FB)); void'(f.unpack_bytes(FB)); f.record(); o=f; end
    begin
      automatic uvm_anchor_lib l=new; automatic uvm_anchor_lib0 l0=new; automatic uvm_anchor_pseq ps=new;
      automatic uvm_line_printer lp=uvm_line_printer::get_default(); automatic uvm_tree_printer tp=uvm_tree_printer::get_default();
      void'(l.randomize()); void'(l0.randomize()); void'(ps.randomize()); fork l.start(q); l0.start(q); ps.start(q); run_test(""); join_none
      uvm_anchor_rdb#(int)::go(); uvm_anchor_rdb#(string)::go(); uvm_anchor_rdb#(uvm_object)::go();
      uvm_anchor_rdb#(uvm_bitstream_t)::go(); uvm_anchor_rdb#(uvm_active_passive_enum)::go(); uvm_anchor_rdb#(uvm_object_wrapper)::go();
      uvm_anchor_rdb#(uvm_sequence_base)::go(); uvm_anchor_rdb#(uvm_config_object_wrapper)::go(); uvm_anchor_rdb#(uvm_sequence_library_cfg)::go();
    end
    void'(i.randomize()); void'(s.randomize());
  end
  return 1;
endfunction
bit uvm_anchor_used = uvm_anchor_use();
