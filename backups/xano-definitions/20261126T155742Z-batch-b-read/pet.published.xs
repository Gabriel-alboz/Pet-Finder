// LOCAL CANDIDATE. New table requires batch approval before publication.
table pet {
  auth = false

  schema {
    int id
    timestamp created_at?=now
    timestamp updated_at?=now
    int owner_id {
      table = "user"
    }
  
    text name filters=trim
    enum species {
      values = ["CAO", "GATO", "OUTRO"]
    }
  
    text breed? filters=trim
    enum sex {
      values = ["MACHO", "FEMEA", "DESCONHECIDO"]
    }
  
    int? age_months? filters=min:0
    enum age_range {
      values = ["FILHOTE", "ADULTO", "IDOSO", "DESCONHECIDO"]
    }
  
    enum size {
      values = ["PEQUENO", "MEDIO", "GRANDE", "DESCONHECIDO"]
    }
  
    decimal? weight_kg? filters=min:0
    text color? filters=trim
    text description filters=trim
    text personality? filters=trim
    enum energy_level? {
      values = ["BAIXO", "MODERADO", "ALTO", "DESCONHECIDO"]
    }
  
    bool? compatible_children?
    bool? compatible_animals?
    bool? vaccinated?
    bool? neutered?
    bool? dewormed?
    bool? special_needs?
    text special_needs_description? filters=trim
    json suitable_home_types?
    text city filters=trim
    text uf filters=trim|upper
    enum status?=PAUSADO {
      values = ["DISPONIVEL", "PAUSADO", "ARQUIVADO", "ADOTADO"]
    }
  }

  index = [
    {type: "primary", field: [{name: "id"}]}
    {
      type : "btree"
      field: [{name: "owner_id"}, {name: "created_at", op: "desc"}]
    }
    {
      type : "btree"
      field: [{name: "status"}, {name: "uf"}, {name: "city"}]
    }
    {
      type : "btree"
      field: [{name: "status"}, {name: "species"}, {name: "size"}]
    }
  ]
}