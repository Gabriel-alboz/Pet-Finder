# Design

## Decisions

O contrato em `staging/pet-chat` amplia o POST existente. A flag fica desligada até comprovar unicidade e autorização no Xano.

A publicação usa o campo opcional `conversation.pet_id` e o índice único
de adotante, pet e ONG. O campo `notification.request_id` é anulável
para permitir a gravação conjunta de mensagem e notificação sem adoção.
