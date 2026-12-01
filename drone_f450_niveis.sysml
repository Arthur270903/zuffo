package DroneDJIF450 {

    private import StandardViewDefinitions::*;

    // =====================================================================
    // ITENS QUE FLUEM PELAS INTERFACES
    // =====================================================================

    item def ComandoRC;
    item def SinalGNSS;
    item def ComandoEstacaoSolo;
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
    // DEFINIÇÕES DE PORTAS (INTERFACES)
    // =====================================================================

    port def PRC {
        ref item comando : ComandoRC;
    }

    port def PGNSS {
        ref item sinal : SinalGNSS;
    }

    port def PGCS {
        ref item comando : ComandoEstacaoSolo;
    }

    port def PTel {
        ref item dados : Telemetria;
    }

    port def PEn {
        ref item energia : EnergiaEletrica;
    }

    port def PAmb {
        ref item grandeza : VariavelAmbiental;
    }

    port def PEmp {
        ref item forca : EmpuxoTorque;
    }

    port def PCal {
        ref item calor : CalorDissipado;
    }

    port def PStat {
        ref item status : IndicacaoStatus;
    }

    port def PDad {
        ref item dados : DadosSensores;
    }

    port def PCtrl {
        ref item sinal : SinalControle;
    }

    port def PDms {
        ref item dados : DadosMissao;
    }

    // =====================================================================
    // ATORES E SISTEMAS EXTERNOS (FRONTEIRA DO NÍVEL 0)
    // =====================================================================

    part def Piloto {
        doc /* Rádio controle 2,4 GHz. Indicadores locais. */
        port rcOut : PRC;
        port statusIn : PStat;
    }

    part def EstacaoSolo {
        doc /* Comandos e parâmetros. Telemetria. */
        port comandoOut : PGCS;
        port telemetriaIn : PTel;
    }

    part def ConstelacaoGNSS {
        doc /* Sinais L1/L2. */
        port sinalOut : PGNSS;
    }

    part def BateriaLiPo {
        doc /* LiPo 3S/4S. */
        port energiaOut : PEn;
    }

    part def Ambiente {
        doc /* Pressão, vento e campo magnético. Gravidade e reação aerodinâmica. */
        port variaveisOut : PAmb;
        port empuxoIn : PEmp;
        port calorIn : PCal;
    }

    // =====================================================================
    // NÍVEL 0 — O DRONE COMO CAIXA-PRETA
    // =====================================================================

    part def DroneF450 {
        doc /* Controlador de voo, ESCs, motores e hélices. IMU, barômetro, magnetômetro e GNSS. Rádio RC, telemetria e indicadores. */
        port rc : PRC;
        port gnss : PGNSS;
        port gcs : PGCS;
        port energia : PEn;
        port ambiente : PAmb;
        port telemetria : PTel;
        port indicadores : PStat;
        port propulsao : PEmp;
        port termica : PCal;
    }

    part def ContextoNivel0 {
        doc /* Diagrama de contexto: drone (caixa-preta) e seus interlocutores externos. */
        part piloto : Piloto;
        part estacao : EstacaoSolo;
        part gnss : ConstelacaoGNSS;
        part bateria : BateriaLiPo;
        part ambiente : Ambiente;
        part drone : DroneF450;

        // Interface usuário-sistema: comandos do rádio controle e indicadores locais.
        flow of ComandoRC from piloto.rcOut to drone.rc;
        flow of IndicacaoStatus from drone.indicadores to piloto.statusIn;

        // Interface usuário-sistema: estação de solo (comandos e telemetria).
        flow of ComandoEstacaoSolo from estacao.comandoOut to drone.gcs;
        flow of Telemetria from drone.telemetria to estacao.telemetriaIn;

        // Interface sistema-ambiente: rádio-navegação e perturbações.
        flow of SinalGNSS from gnss.sinalOut to drone.gnss;
        flow of VariavelAmbiental from ambiente.variaveisOut to drone.ambiente;

        // Energia e saídas físicas.
        flow of EnergiaEletrica from bateria.energiaOut to drone.energia;
        flow of EmpuxoTorque from drone.propulsao to ambiente.empuxoIn;
        flow of CalorDissipado from drone.termica to ambiente.calorIn;
    }

    // =====================================================================
    // NÍVEL 1 — MACROBLOCOS FUNCIONAIS DO DRONE
    // =====================================================================

    part def SistemaEnergia {
        doc /* Armazena energia (bateria LiPo). Regula e distribui alimentação. Monitora tensão, corrente e carga. */
        port entradaBateria : PEn;
        port potenciaMotores : PEn;
        port alimentacaoAvionica : PEn;
    }

    part def SistemaSensoriamento {
        doc /* Mede o estado do drone e do ambiente. IMU, magnetômetro, barômetro, GPS e outros sensores. */
        port ambienteIn : PAmb;
        port gnssIn : PGNSS;
        port alimentacao : PEn;
        port dados : PDad;
    }

    part def SistemaComunicacao {
        doc /* Recebe comandos do rádio controle. Envia e recebe telemetria. Permite atualização de parâmetros. */
        port rcIn : PRC;
        port gcsIn : PGCS;
        port alimentacao : PEn;
        port comandos : PCtrl;
        port telemetriaIn : PTel;
        port telemetriaOut : PTel;
        port dadosMissaoIn : PDms;
    }

    part def SistemaProcessamentoControle {
        doc /* Executa o firmware de voo. Realiza fusão sensorial. Estima posição e atitude. Executa algoritmos de controle e missão. */
        port alimentacao : PEn;
        port sensoresIn : PDad;
        port comandosIn : PCtrl;
        port controleOut : PCtrl;
        port telemetriaOut : PTel;
        port indicadoresOut : PStat;
    }

    part def SistemaAtuacao {
        doc /* ESCs convertem comandos em potência. Rotacionam as hélices. Produzem empuxo e torque. */
        port controleIn : PCtrl;
        port potenciaIn : PEn;
        port empuxoOut : PEmp;
        port calorOut : PCal;
    }

    part def EstruturaMecanica {
        doc /* Chassi, braços e suportes. Sustenta os componentes. Absorve esforços. */
    }

    part def SistemaCargaUtil {
        doc /* Equipamentos da missão (câmera, sensores etc.). Compartilha energia e comunicação. */
        port alimentacao : PEn;
        port dadosMissao : PDms;
    }

    part def DroneNivel1 {
        doc /* Decomposição funcional do drone em sete macroblocos e seus fluxos internos. */
        part energia : SistemaEnergia;
        part sensoriamento : SistemaSensoriamento;
        part comunicacao : SistemaComunicacao;
        part processamento : SistemaProcessamentoControle;
        part atuacao : SistemaAtuacao;
        part estrutura : EstruturaMecanica;
        part cargaUtil : SistemaCargaUtil;

        // Fluxo de energia: bateria -> energia -> atuação (alta potência) e aviônica (baixa potência).
        flow of EnergiaEletrica from energia.potenciaMotores to atuacao.potenciaIn;
        flow of EnergiaEletrica from energia.alimentacaoAvionica to sensoriamento.alimentacao;
        flow of EnergiaEletrica from energia.alimentacaoAvionica to comunicacao.alimentacao;
        flow of EnergiaEletrica from energia.alimentacaoAvionica to processamento.alimentacao;
        flow of EnergiaEletrica from energia.alimentacaoAvionica to cargaUtil.alimentacao;

        // Fluxo de dados sensoriais: sensoriamento -> processamento.
        flow of DadosSensores from sensoriamento.dados to processamento.sensoresIn;

        // Fluxo de comando: comunicação -> processamento -> atuação.
        flow of SinalControle from comunicacao.comandos to processamento.comandosIn;
        flow of SinalControle from processamento.controleOut to atuacao.controleIn;

        // Fluxo de telemetria: processamento -> comunicação (e daí para a estação de solo).
        flow of Telemetria from processamento.telemetriaOut to comunicacao.telemetriaIn;

        // Dados da missão: carga útil -> comunicação (e daí para a estação de solo).
        flow of DadosMissao from cargaUtil.dadosMissao to comunicacao.dadosMissaoIn;
    }

    // =====================================================================
    // VIEWS SYSML v2
    // =====================================================================

    view Nivel0 : InterconnectionView {
        doc /* Nível 0: contexto caixa-preta do DJI F450. */
        expose ContextoNivel0;
    }

    view Nivel1 : InterconnectionView {
        doc /* Nível 1: macroblocos funcionais e fluxos internos. */
        expose DroneNivel1;
    }
}
