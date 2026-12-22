//
//------------------------------------------------------------------------------
// Copyright 2011 AMD
// Copyright 2007-2018 Cadence Design Systems, Inc.
// Copyright 2018 Cisco Systems, Inc.
// Copyright 2014 Intel Corporation
// Copyright 2007-2020 Mentor Graphics Corporation
// Copyright 2014-2024 NVIDIA Corporation
// Copyright 2018 Qualcomm, Inc.
// Copyright 2011-2014 Synopsys, Inc.
//   All Rights Reserved Worldwide
//
//   Licensed under the Apache License, Version 2.0 (the
//   "License"); you may not use this file except in
//   compliance with the License.  You may obtain a copy of
//   the License at
//
//       http://www.apache.org/licenses/LICENSE-2.0
//
//   Unless required by applicable law or agreed to in
//   writing, software distributed under the License is
//   distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
//   CONDITIONS OF ANY KIND, either express or implied.  See
//   the License for the specific language governing
//   permissions and limitations under the License.
//------------------------------------------------------------------------------

//----------------------------------------------------------------------
// Git details (see DEVELOPMENT.md):
//
// $File:     src/base/uvm_registry.svh $
// $Rev:      2024-02-08 13:43:04 -0800 $
// $Hash:     29e1e3f8ee4d4aa2035dba1aba401ce1c19aa340 $
//
//----------------------------------------------------------------------


// MODIFIED FILE: compact version for faster Verilator builds.
// The public API of the four registry classes is unchanged. The logic that the original repeats for every
// registered type (uvm_registry_common) is kept once, in the non-parameterized class uvm_registry_base.

`ifndef UVM_REGISTRY_SVH
`define UVM_REGISTRY_SVH

virtual class uvm_registry_base extends uvm_object_wrapper;
  string m__type_aliases[$];

  virtual function void initialize();
    uvm_factory factory = uvm_factory::get();
    factory.register(this);
    foreach (m__type_aliases[i]) factory.set_type_alias(m__type_aliases[i], this);
  endfunction

  function string m_name(string tname);
    if (tname == "<unknown>" && m__type_aliases.size() != 0) return m__type_aliases[0];
    return tname;
  endfunction

  function void m_abstract_error(bit is_comp, string name, uvm_component parent);
    if (is_comp) `uvm_error(
      "UVM/ABST_RGTRY/CREATE_ABSTRACT_CMPNT",
      $sformatf( "Cannot create an instance of abstract class %s (with name %s and parent %s). Check for missing factory overrides for %s.", this.get_type_name(), name, parent.get_full_name(), this.get_type_name() )
    )
    else `uvm_error(
      "UVM/ABST_RGTRY/CREATE_ABSTRACT_OBJ",
      $sformatf( "Cannot create an instance of abstract class %s (with name %s). Check for missing factory overrides for %s.", this.get_type_name(), name, this.get_type_name() )
    )
  endfunction

  function bit m_set_alias(string alias_name);
    m__type_aliases.push_back(alias_name);
    m__type_aliases.sort();
    if (uvm_pkg::get_core_state() != UVM_CORE_UNINITIALIZED) begin
      uvm_factory factory = uvm_factory::get();
      if (factory.is_type_registered(this)) factory.set_type_alias(alias_name, this);
    end
    return 1;
  endfunction

  function bit m_deferred_init();
    if (uvm_pkg::get_core_state() == UVM_CORE_UNINITIALIZED) uvm_pkg::uvm_deferred_init.push_back(this);
    else initialize();
    return 1;
  endfunction

  function uvm_object m_create(bit is_comp, string name, uvm_component parent, string contxt);
    uvm_coreservice_t cs = uvm_coreservice_t::get();
    uvm_factory factory = cs.get_factory();
    if (contxt == "" && parent != null) contxt = parent.get_full_name();
    if (is_comp) return factory.create_component_by_type(this, contxt, name, parent);
    return factory.create_object_by_type(this, contxt, name);
  endfunction

  function void m_create_failed(bit is_comp, uvm_object obj, string name, uvm_component parent, string contxt);
    string msg;
    if (contxt == "" && parent != null) contxt = parent.get_full_name();
    msg = {"Factory did not return a ", is_comp ? "component" : "object", " of type '", get_type_name(),
      "'. A component of type '", obj == null ? "null" : obj.get_type_name(),
      "' was returned instead. Name=", name, " Parent=",
      parent == null ? "null" : parent.get_type_name(), " contxt=", contxt};
    uvm_report_fatal("FCTTYP", msg, UVM_NONE);
  endfunction

  function void m_type_override(uvm_object_wrapper override_type, bit replace);
    uvm_factory factory = uvm_factory::get();
    factory.set_type_override_by_type(this, override_type, replace);
  endfunction

  function void m_inst_override(uvm_object_wrapper override_type, string inst_path, uvm_component parent);
    uvm_factory factory = uvm_factory::get();
    if (parent != null) begin
      if (inst_path == "") inst_path = parent.get_full_name();
      else inst_path = {parent.get_full_name(), ".", inst_path};
    end
    factory.set_inst_override_by_type(this, override_type, inst_path);
  endfunction
endclass

class uvm_component_registry #(type T=uvm_component, string Tname="<unknown>") extends uvm_registry_base;
  typedef uvm_component_registry #(T,Tname) this_type;
  local static this_type m_inst;
  local static bit m__initialized = m_init();

  local static function bit m_init();
    this_type r = get();
    return r.m_deferred_init();
  endfunction

  static function this_type get();
    if (m_inst == null) m_inst = new();
    return m_inst;
  endfunction

  virtual function uvm_component create_component(string name, uvm_component parent);
    T obj;
    obj = new(name, parent);
    return obj;
  endfunction

  virtual function string get_type_name();
    return m_name(Tname);
  endfunction

  static function string type_name();
    this_type r = get();
    return r.m_name(Tname);
  endfunction

  static function T create(string name, uvm_component parent, string contxt="");
    this_type r = get();
    uvm_object obj = r.m_create(1, name, parent, contxt);
    if (!$cast(create, obj)) r.m_create_failed(1, obj, name, parent, contxt);
  endfunction

  static function void set_type_override(uvm_object_wrapper override_type, bit replace=1);
    this_type r = get();
    r.m_type_override(override_type, replace);
  endfunction

  static function void set_inst_override(uvm_object_wrapper override_type, string inst_path,
                                         uvm_component parent=null);
    this_type r = get();
    r.m_inst_override(override_type, inst_path, parent);
  endfunction

  static function bit set_type_alias(string alias_name);
    this_type r = get();
    return r.m_set_alias(alias_name);
  endfunction
endclass

class uvm_object_registry #(type T=uvm_object, string Tname="<unknown>") extends uvm_registry_base;
  typedef uvm_object_registry #(T,Tname) this_type;
  local static this_type m_inst;
  local static bit m__initialized = m_init();

  local static function bit m_init();
    this_type r = get();
    return r.m_deferred_init();
  endfunction

  static function this_type get();
    if (m_inst == null) m_inst = new();
    return m_inst;
  endfunction

  virtual function uvm_object create_object(string name="");
    T obj;
    if (name == "") obj = new();
    else obj = new(name);
    return obj;
  endfunction

  virtual function string get_type_name();
    return m_name(Tname);
  endfunction

  static function string type_name();
    this_type r = get();
    return r.m_name(Tname);
  endfunction

  static function T create(string name="", uvm_component parent=null, string contxt="");
    this_type r = get();
    uvm_object obj = r.m_create(0, name, parent, contxt);
    if (!$cast(create, obj)) r.m_create_failed(0, obj, name, parent, contxt);
  endfunction

  static function void set_type_override(uvm_object_wrapper override_type, bit replace=1);
    this_type r = get();
    r.m_type_override(override_type, replace);
  endfunction

  static function void set_inst_override(uvm_object_wrapper override_type, string inst_path,
                                         uvm_component parent=null);
    this_type r = get();
    r.m_inst_override(override_type, inst_path, parent);
  endfunction

  static function bit set_type_alias(string alias_name);
    this_type r = get();
    return r.m_set_alias(alias_name);
  endfunction
endclass

class uvm_abstract_component_registry #(type T=uvm_component, string Tname="<unknown>") extends uvm_registry_base;
  typedef uvm_abstract_component_registry #(T,Tname) this_type;
  local static this_type m_inst;
  local static bit m__initialized = m_init();

  local static function bit m_init();
    this_type r = get();
    return r.m_deferred_init();
  endfunction

  static function this_type get();
    if (m_inst == null) m_inst = new();
    return m_inst;
  endfunction

  virtual function uvm_component create_component(string name, uvm_component parent);
    m_abstract_error(1, name, parent);
    return null;
  endfunction

  virtual function string get_type_name();
    return m_name(Tname);
  endfunction

  static function string type_name();
    this_type r = get();
    return r.m_name(Tname);
  endfunction

  static function T create(string name, uvm_component parent, string contxt="");
    this_type r = get();
    uvm_object obj = r.m_create(1, name, parent, contxt);
    if (!$cast(create, obj)) r.m_create_failed(1, obj, name, parent, contxt);
  endfunction

  static function void set_type_override(uvm_object_wrapper override_type, bit replace=1);
    this_type r = get();
    r.m_type_override(override_type, replace);
  endfunction

  static function void set_inst_override(uvm_object_wrapper override_type, string inst_path,
                                         uvm_component parent=null);
    this_type r = get();
    r.m_inst_override(override_type, inst_path, parent);
  endfunction

  static function bit set_type_alias(string alias_name);
    this_type r = get();
    return r.m_set_alias(alias_name);
  endfunction
endclass

class uvm_abstract_object_registry #(type T=uvm_object, string Tname="<unknown>") extends uvm_registry_base;
  typedef uvm_abstract_object_registry #(T,Tname) this_type;
  local static this_type m_inst;
  local static bit m__initialized = m_init();

  local static function bit m_init();
    this_type r = get();
    return r.m_deferred_init();
  endfunction

  static function this_type get();
    if (m_inst == null) m_inst = new();
    return m_inst;
  endfunction

  virtual function uvm_object create_object(string name="");
    m_abstract_error(0, name, null);
    return null;
  endfunction

  virtual function string get_type_name();
    return m_name(Tname);
  endfunction

  static function string type_name();
    this_type r = get();
    return r.m_name(Tname);
  endfunction

  static function T create(string name="", uvm_component parent=null, string contxt="");
    this_type r = get();
    uvm_object obj = r.m_create(0, name, parent, contxt);
    if (!$cast(create, obj)) r.m_create_failed(0, obj, name, parent, contxt);
  endfunction

  static function void set_type_override(uvm_object_wrapper override_type, bit replace=1);
    this_type r = get();
    r.m_type_override(override_type, replace);
  endfunction

  static function void set_inst_override(uvm_object_wrapper override_type, string inst_path,
                                         uvm_component parent=null);
    this_type r = get();
    r.m_inst_override(override_type, inst_path, parent);
  endfunction

  static function bit set_type_alias(string alias_name);
    this_type r = get();
    return r.m_set_alias(alias_name);
  endfunction
endclass

`endif // UVM_REGISTRY_SVH
