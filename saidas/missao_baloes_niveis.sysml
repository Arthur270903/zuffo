package MissaoBaloesMini4Pro {

    private import StandardViewDefinitions::*;

    doc /* Modelo SysML v2 — entrega intermediaria P2/PSI3442 (27/11/2026).
         Integrantes: Arthur Santos Alencar (13684745);
         Isis Katherine Jardim Alves Moreira (14580626);
         Larissa Scomparim Sueiro (14587234).
         Mesma estrutura de decomposicao dos diagramas da P1, adaptada ao
         DJI Mini 4 Pro e a missao dos baloes: GNSS substituido por camera/
         visao interna, radio RC substituido pelo DJI Mobile SDK e simulador
         incluido como ambiente de teste. */

    // =====================================================================
    // ITENS QUE FLUEM PELAS INTERFACES
    // =====================================================================

    item def ComandoRC;
    item def SinalCamera;
    item def ImagemSimulada;
    item def ComandoEstacaoSolo;
    item def ConfiguracaoCenario;
    item def Telemetria;
    item def EnergiaEletrica;
    item def VariavelAmbiental;
    item def EmpuxoTorque;
    item def CalorDissipado;
    item def IndicacaoStatus;
    item def DadosSensores;
    item def SinalControle;
    item def DadosMissao;

    // =====================================================================
    // DEFINICOES DE PORTAS
    // =====================================================================

    port def PRC { ref item comando : ComandoRC; }
    port def PCam { ref item imagem : SinalCamera; }
    port def PSimImage { ref item imagem : ImagemSimulada; }
    port def PGCS { ref item comando : ComandoEstacaoSolo; }
    port def PCfgSim { ref item config : ConfiguracaoCenario; }
    port def PTel { ref item dados : Telemetria; }
    port def PEn { ref item energia : EnergiaEletrica; }
    port def PAmb { ref item grandeza : VariavelAmbiental; }
    port def PEmp { ref item forca : EmpuxoTorque; }
    port def PCal { ref item calor : CalorDissipado; }
    port def PStat { ref item status : IndicacaoStatus; }
    port def PDad { ref item dados : DadosSensores; }
    port def PCtrl { ref item sinal : SinalControle; }
    port def PDms { ref item dados : DadosMissao; }

    // =====================================================================
    // ATORES E SISTEMAS EXTERNOS (FRONTEIRA DO NÍVEL 0)
    // =====================================================================

    part def Operador {
        doc /* Comandos de inicio e interrupcao. Indicadores locais. */
        port comandoOut : PRC;
        port statusIn : PStat;
    }

    part def EstacaoSolo {
        doc /* Comandos e parametros via Mobile SDK. Telemetria e logs. */
        port comandoOut : PGCS;
        port telemetriaIn : PTel;
    }

    part def Simulador {
        doc /* Cena sintetica. Verdade de referencia nao vai ao algoritmo. */
        port configIn : PCfgSim;
        port imagemOut : PSimImage;
    }

    part def BateriaLiPo {
        doc /* Bateria de voo inteligente do Mini 4 Pro. */
        port energiaOut : PEn;
    }

    part def Ambiente {
        doc /* Paredes, piso, mobiliario e iluminacao. Baloes alvo e nao alvo.
              Pressao e vento. */
        port cenaOut : PCam;
        port variaveisOut : PAmb;
        port empuxoIn : PEmp;
        port calorIn : PCal;
    }

    // =====================================================================
    // NÍVEL 0 — O DRONE COMO CAIXA-PRETA
    // =====================================================================

    part def DroneMini4Pro {
        doc /* Camera, sensores, firmware de missao, motores e helices.
              Decolagem a 1,80 m, quadrado de 1,50 m e 60 s em cada vertice.
              Aproximacao a 0 < d <= 0,05 m por 60 s. */
        port rc : PRC;
        port camera : PCam;
        port imagemSim : PSimImage;
        port gcs : PGCS;
        port configSim : PCfgSim;
        port energia : PEn;
        port ambiente : PAmb;
        port telemetria : PTel;
        port indicadores : PStat;
        port propulsao : PEmp;
        port termica : PCal;
    }

    part def ContextoNivel0 {
        doc /* Diagrama de contexto: drone caixa-preta e seus interlocutores. */
        part operador : Operador;
        part estacao : EstacaoSolo;
        part simulador : Simulador;
        part bateria : BateriaLiPo;
        part ambiente : Ambiente;
        part drone : DroneMini4Pro;

        // Interface operador-sistema.
        flow of ComandoRC from operador.comandoOut to drone.rc;
        flow of IndicacaoStatus from drone.indicadores to operador.statusIn;

        // Interface estacao de solo: comandos, parametros e telemetria.
        flow of ComandoEstacaoSolo from estacao.comandoOut to drone.gcs;
        flow of Telemetria from drone.telemetria to estacao.telemetriaIn;

        // Ambiente de teste: cena sintetica e parametros do cenario.
        flow of ImagemSimulada from simulador.imagemOut to drone.imagemSim;
        flow of ConfiguracaoCenario from drone.configSim to simulador.configIn;

        // Interface sistema-ambiente: camera, perturbacoes e saidas fisicas.
        flow of SinalCamera from ambiente.cenaOut to drone.camera;
        flow of VariavelAmbiental from ambiente.variaveisOut to drone.ambiente;
        flow of EnergiaEletrica from bateria.energiaOut to drone.energia;
        flow of EmpuxoTorque from drone.propulsao to ambiente.empuxoIn;
        flow of CalorDissipado from drone.termica to ambiente.calorIn;
    }

    // =====================================================================
    // NÍVEL 1 — MACROBLOCOS FUNCIONAIS DO DRONE
    // =====================================================================

    part def SistemaEnergia {
        doc /* Armazena energia. Regula e distribui alimentacao. Monitora
              tensao e carga. */
        port entradaBateria : PEn;
        port potenciaMotores : PEn;
        port alimentacaoAvionica : PEn;
    }

    part def SistemaSensoriamentoPercepcao {
        doc /* Adquire imagens da camera. Detecta e classifica baloes por cor.
              Mede estado e ambiente. IMU, barometro e camera. */
        port ambienteIn : PAmb;
        port cameraIn : PCam;
        port imagemSimIn : PSimImage;
        port alimentacao : PEn;
        port dados : PDad;
    }

    part def SistemaComunicacao {
        doc /* Recebe comandos via Mobile SDK. Envia telemetria, eventos e
              parametros. */
        port rcIn : PRC;
        port gcsIn : PGCS;
        port alimentacao : PEn;
        port comandos : PCtrl;
        port telemetriaIn : PTel;
        port telemetriaOut : PTel;
        port dadosMissaoIn : PDms;
    }

    part def SistemaProcessamentoControle {
        doc /* Estima estado e distancia. Planeja busca, aproximacao e
              afastamento. Supervisiona falhas e registra eventos. */
        port alimentacao : PEn;
        port sensoresIn : PDad;
        port comandosIn : PCtrl;
        port controleOut : PCtrl;
        port telemetriaOut : PTel;
        port indicadoresOut : PStat;
    }

    part def SistemaAtuacao {
        doc /* ESCs e motores. Controla trajetoria, pairado e pouso suave.
              Gera empuxo e torque. */
        port controleIn : PCtrl;
        port potenciaIn : PEn;
        port empuxoOut : PEmp;
        port calorOut : PCal;
    }

    part def EstruturaMecanica {
        doc /* Chassi, bracos e suportes. Sustenta os componentes e absorve
              esforcos. */
    }

    part def SistemaCargaUtilRegistro {
        doc /* Camera da missao. Compartilha energia e comunicacao. Exporta
              logs com alvo, distancia e tempo. */
        port alimentacao : PEn;
        port dadosMissao : PDms;
    }

    part def DroneNivel1 {
        doc /* Decomposicao funcional do drone em sete macroblocos e seus
              fluxos internos, no mesmo padrao dos diagramas da P1. */
        part energia : SistemaEnergia;
        part sensoriamento : SistemaSensoriamentoPercepcao;
        part processamento : SistemaProcessamentoControle;
        part comunicacao : SistemaComunicacao;
        part atuacao : SistemaAtuacao;
        part estrutura : EstruturaMecanica;
        part cargaUtil : SistemaCargaUtilRegistro;

        // Fluxo de energia: bateria -> energia -> atuacao e avionica.
        flow of EnergiaEletrica from energia.potenciaMotores to atuacao.potenciaIn;
        flow of EnergiaEletrica from energia.alimentacaoAvionica to sensoriamento.alimentacao;
        flow of EnergiaEletrica from energia.alimentacaoAvionica to comunicacao.alimentacao;
        flow of EnergiaEletrica from energia.alimentacaoAvionica to processamento.alimentacao;
        flow of EnergiaEletrica from energia.alimentacaoAvionica to cargaUtil.alimentacao;

        // Fluxo de dados sensoriais e imagem: sensoriamento -> processamento.
        flow of DadosSensores from sensoriamento.dados to processamento.sensoresIn;

        // Fluxo de comando: comunicacao -> processamento -> atuacao.
        flow of SinalControle from comunicacao.comandos to processamento.comandosIn;
        flow of SinalControle from processamento.controleOut to atuacao.controleIn;

        // Telemetria e dados da missao.
        flow of Telemetria from processamento.telemetriaOut to comunicacao.telemetriaIn;
        flow of DadosMissao from cargaUtil.dadosMissao to comunicacao.dadosMissaoIn;
    }

    // =====================================================================
    // ESTADOS E REQUISITOS (ENTREGA DE 27/11)
    // =====================================================================

    state def EstadoMissao {
        doc /* Estados do fluxo de missao, reutilizados entre os dois projetos. */
        state espera;
        state decolagem;
        state deslocamento;
        state permanencia;
        state retorno;
        state pouso;
        state falha;
    }

    part def ControleMissao {
        state modo : EstadoMissao {
            transition first espera then decolagem;
            transition first decolagem then deslocamento;
            transition first deslocamento then permanencia;
            transition first permanencia then deslocamento;
            transition first deslocamento then retorno;
            transition first retorno then pouso;
            transition first decolagem then falha;
            transition first deslocamento then falha;
            transition first permanencia then falha;
            transition first retorno then falha;
        }
    }

    requirement def ReqP01 {
        doc /* Decolar verticalmente ate 1,80 m; declarar o ponto de referencia. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqP02 {
        doc /* Quadrado de arestas 1,50 m a 1,80 m: A(0,0), B(1,50,0),
              C(1,50,1,50), D(0,1,50). */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqP03 {
        doc /* Permanecer pairado pelo menos 60 s continuos em A, B, C e D. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqP04 {
        doc /* Retornar ao ponto inicial e pousar suavemente. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqP05 {
        doc /* Tolerancias propostas: posicao +-0,20 m, altitude 1,80 +-0,10 m,
              |v_horizontal| <= 0,10 m/s e |v_z| <= 0,30 m/s no toque. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqP06 {
        doc /* Modelo SysML nos niveis 0, 1 e n, logs e estados de voo. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqR01 {
        doc /* Carregar cores-alvo, limites e parametros de arquivo documentado. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqR02 {
        doc /* Detectar e classificar baloes nas imagens da camera em voo real. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqR03 {
        doc /* Busca, selecao, aproximacao, confirmacao, afastamento e proximo
              alvo ate concluir ou abortar. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqR04 {
        doc /* 0 < d <= 0,05 m entre a bexiga e o envelope do drone, incluindo
              helices, por 60 s continuos sem colisao. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqR05 {
        doc /* Estimar distancia com observacoes disponiveis e justificar a
              incerteza; verdade de referencia nao entra no algoritmo. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqR06 {
        doc /* Evitar paredes, teto, piso, mobiliario e baloes nao alvo. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqR07 {
        doc /* Tratar ausencia de alvos, perda de deteccao, tempo excedido,
              comunicacao perdida e energia insuficiente. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqR08 {
        doc /* Estado, alvo, distancia, tempo, eventos e falhas em painel,
              com logs exportaveis. */
        subject alvo : DroneMini4Pro;
    }

    requirement def ReqR09 {
        doc /* Reproducibilidade com dependencias, versoes e parametros. */
        subject alvo : DroneMini4Pro;
    }

    // =====================================================================
    // VIEWS SYSML v2
    // =====================================================================

    view Nivel0 : InterconnectionView {
        doc /* Nivel 0: contexto caixa-preta do DJI Mini 4 Pro. */
        expose ContextoNivel0;
    }

    view Nivel1 : InterconnectionView {
        doc /* Nivel 1: macroblocos funcionais e fluxos internos. */
        expose DroneNivel1;
    }
}
