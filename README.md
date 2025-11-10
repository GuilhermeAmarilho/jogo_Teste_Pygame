# Trabalho 4 - Simulação de Colisões com ECS

## Desenvolvido por:
- Guilherme Amarilho

## Resumo do projeto:

O jogo desenvolvido é um arena shooter 2D no estilo The Binding of Isaac, onde o jogador controla um personagem central que deve sobreviver o máximo possível enfrentando ondas de inimigos que se aproximam de todas as direções. O objetivo é acumular pontos eliminando inimigos com tiros direcionais, enquanto evita colisões que causam derrota imediata.

A mecânica combina movimentação livre com as teclas WASD e disparo independente com as setas do teclado, exigindo do jogador coordenação entre fuga e ataque. Os inimigos são gerados com velocidades e cores variadas, representando diferentes níveis de dificuldade e valores de pontuação. À medida que o jogador acumula pontos, pode atingir a condição de vitória.

Toda a lógica do jogo foi implementada com o paradigma ECS (Entity-Component-System), utilizando a biblioteca Esper, o que garante uma estrutura modular, organizada e extensível — permitindo adicionar novos comportamentos ou entidades sem alterar o núcleo do código.

## Componentes (ECS)
- Position(x, y): posição 2D.
- Velocity(vx, vy): velocidade 2D.
- CircleCollider(r): raio para colisão.
- Sprite(image, width, height, frame…): desenho 2D do player/inimigos.
- Shooter(cooldown, timer, ax, ay, lock_timer, last_angle): tiro e microanimação.
- Score(value): placar em décimos.
- EnemyValue(tenths): valor do inimigo abatido.
- GameState(running, lose, win): estado global.
- Tags: PlayerTag, EnemyTag, BulletTag.

## Sistemas (ECS)
- InputSystem: lê teclado (WASD para mover; setas para atirar), cria balas, toca som de tiro.
- MovementSystem: integra posições pela velocidade (dt).
- ClampSystem: mantém o player dentro da tela.
- EnemySpawnSystem: gera inimigos 8 direções, usando spritesheet (48×48). Tipos com velocidades e pesos diferentes.
- EnemyHomingSystem: ajusta a direção do inimigo para perseguir o player.
- CollisionSystem: 
  • bala × inimigo → remove, soma pontuação por tipo, toca som; 
  • player × inimigo → pausa, derrota, toca som.
- WinSystem: pausa e marca vitória ao atingir a meta de score.
- RenderSystem: fundo, sprites (player com rotação pelo ângulo), balas com rastro, HUD e overlays.
- CleanupSystem: remove entidades fora da tela.

## Lógica de colisão
- Modelo: colisão **círculo × círculo** com raio em `CircleCollider.r`.
- Teste: `(dx*dx + dy*dy) <= (r_total*r_total)`, onde `r_total = r1 + r2`.
- Casos tratados:
  • bala × inimigo: acumula `EnemyValue.tenths` em `Score.value` (décimos); remove ambos.
  • player × inimigo: `GameState.running = False`, `lose = True`.

## Pontuação e vitória/derrota
- Score mostrado como número com 1 casa decimal (décimos/10.0).
- Vitória: `Score.value >= WIN_SCORE_TENTHS` (config.py) → `win = True`.
- Derrota: contato do player com inimigo → `lose = True`.

## Execução
- Dependências: `pygame`, `esper`.
- Como rodar: `python main.py`
- Controles: WASD mover; setas atirar; R reiniciar; ESC sair.

## Vídeo de execução
- Link: https://youtu.be/HjzHd9igytM