package MissaoBaloesNivelN {

    private import StandardViewDefinitions::*;
    private import ScalarValues::*;
    private import MissaoBaloesMini4Pro::*;

    doc /* Niveis 2, 3 e 4 da decomposicao do DJI Mini 4 Pro para a missao
         dos baloes (P2/PSI3442). O nivel 2 detalha os sete macroblocos do
         nivel 1; o nivel 3 detalha modulos e servicos; o nivel 4 fixa os
         contratos das funcoes folha, com entradas, saidas, taxa, unidade,
         erro tratado e teste previsto. */

    // =====================================================================
    // TIPOS DE DADOS USADOS NOS CONTRATOS DO NIVEL 4
    // =====================================================================

    item def MissionConfig;
    item def CameraFrame;
    item def DetectionSet;
    item def BalloonClass;
    item def SensorSample;
    item def SensorFusionState;
    item def PoseEstimate;
    item def DistanceEstimate;
    item def TargetSelection;
    item def WaypointPlan;
    item def FlightCommand;
    item def SafetyVerdict;
    item def HoverCommand;
    item def MissionState;
    item def ObstacleMap;
    item def BatteryState;
    item def TelemetryFrame;
    item def LogEvent;
    item def CommandAck;
    item def ConfigValidation;

    // =====================================================================
    // NIVEL 2 — SUBSISTEMAS FUNCIONAIS
    // =====================================================================

    part def MonitoramentoBateria {
        doc /* Mede tensao, corrente e carga; estima autonomia. */
        part batteryMonitor : BatteryMonitor;
        part chargeEstimator : ChargeEstimator;
    }

    part def RegulacaoDistribuicao {
        doc /* Regula tensao e distribui potencia para avionica e motores. */
        part powerDistribution : PowerDistribution;
        part voltageRegulator : VoltageRegulator;
    }

    part def EnergiaN2 {
        doc /* 1.1 monitoramento da bateria e 1.2 regulacao/distribuicao. */
        part monitoramento : MonitoramentoBateria;
        part distribuicao : RegulacaoDistribuicao;
    }

    part def AquisicaoImagens {
        doc /* Captura frames da camera real ou simulada e mantem buffer. */
        part cameraService : CameraService;
        part frameBuffer : FrameBuffer;
    }

    part def DeteccaoClassificacao {
        doc /* Detecta baloes por cor e separa alvo de nao alvo. */
        part colorDetector : ColorDetector;
        part balloonClassifier : BalloonClassifier;
    }

    part def FusaoSensorial {
        doc /* Combina IMU, barometro e visao em estado filtrado. */
        part sensorFusion : SensorFusion;
        part attitudeEstimator : AttitudeEstimator;
    }

    part def SensoriamentoN2 {
        doc /* 2.1 aquisicao, 2.2 deteccao/classificacao e 2.3 fusao. */
        part aquisicao : AquisicaoImagens;
        part deteccao : DeteccaoClassificacao;
        part fusao : FusaoSensorial;
    }

    part def EstimacaoDistancia {
        doc /* Estima pose e distancia relativa com incerteza declarada. */
        part poseEstimator : PoseEstimator;
        part distanceEstimator : DistanceEstimator;
    }

    part def PlanejamentoMissao {
        doc /* Seleciona alvo, planeja busca/aproximacao/afastamento. */
        part targetSelector : TargetSelector;
        part missionPlanner : MissionPlanner;
        part trajectoryGenerator : TrajectoryGenerator;
    }

    part def SupervisaoSeguranca {
        doc /* Verifica tolerancias, obstaculos, tempo, enlace e energia. */
        part safetySupervisor : SafetySupervisor;
        part failureHandler : FailureHandler;
    }

    part def RegistroEventos {
        doc /* Registra estado, alvo, distancia, tempo e falhas. */
        part eventLogger : EventLogger;
        part logExporter : LogExporter;
    }

    part def ProcessamentoN2 {
        doc /* 3.1 estimacao, 3.2 planejamento, 3.3 supervisao, 3.4 registro. */
        part estimacao : EstimacaoDistancia;
        part planejamento : PlanejamentoMissao;
        part supervisao : SupervisaoSeguranca;
        part registro : RegistroEventos;
    }

    part def AdaptadorDjiSdk {
        doc /* Encapsula o DJI Mobile SDK e despacha comandos. */
        part djiSdkAdapter : DjiSdkAdapter;
        part commandDispatcher : CommandDispatcher;
    }

    part def TelemetriaEnlace {
        doc /* Recebe telemetria, mede latencia e detecta perda de enlace. */
        part telemetryService : TelemetryService;
        part linkMonitor : LinkMonitor;
    }

    part def CarregamentoConfiguracao {
        doc /* Le e valida cores-alvo, limites, tempos e tolerancias. */
        part configLoader : ConfigLoader;
        part configValidator : ConfigValidator;
    }

    part def ComunicacaoN2 {
        doc /* 4.1 adaptador DJI, 4.2 telemetria/enlace, 4.3 configuracao. */
        part adaptador : AdaptadorDjiSdk;
        part telemetria : TelemetriaEnlace;
        part configuracao : CarregamentoConfiguracao;
    }

    part def ControleTrajetoria {
        doc /* Gera comandos de posicao, pairado e pouso suave. */
        part hoverController : HoverController;
        part flightCommandMapper : FlightCommandMapper;
    }

    part def ComandoMotores {
        doc /* Converte comandos em potencia de ESCs e mistura de motores. */
        part escController : EscController;
        part motorMixer : MotorMixer;
    }

    part def AtuacaoN2 {
        doc /* 5.1 controle de trajetoria/pairado e 5.2 comando de motores. */
        part controleVoo : ControleTrajetoria;
        part motores : ComandoMotores;
    }

    part def ChassiBracos {
        doc /* Chassi, bracos e pontos de fixacao. */
        part frameModel : FrameModel;
        part armModel : ArmModel;
    }

    part def SuportesCamera {
        doc /* Suporte da camera e isolamento de vibracao. */
        part cameraMount : CameraMount;
        part vibrationIsolator : VibrationIsolator;
    }

    part def EstruturaN2 {
        doc /* 6.1 chassi/bracos e 6.2 suportes da camera. */
        part chassi : ChassiBracos;
        part suportes : SuportesCamera;
    }

    part def CameraMissao {
        doc /* Camera dedicada a missao e gravacao de frames. */
        part cameraPayload : CameraPayload;
        part frameRecorder : FrameRecorder;
    }

    part def LoggerExportacao {
        doc /* Log da missao e exportacao em CSV/JSON. */
        part missionLog : MissionLog;
        part exportService : ExportService;
    }

    part def CargaUtilN2 {
        doc /* 7.1 camera da missao e 7.2 logger/exportacao. */
        part camera : CameraMissao;
        part logger : LoggerExportacao;
    }

    part def DroneNivel2 {
        doc /* Drone no nivel 2: sete macroblocos e seus subsistemas. */
        part energia : EnergiaN2;
        part sensoriamento : SensoriamentoN2;
        part processamento : ProcessamentoN2;
        part comunicacao : ComunicacaoN2;
        part atuacao : AtuacaoN2;
        part estrutura : EstruturaN2;
        part cargaUtil : CargaUtilN2;
    }

    // =====================================================================
    // NIVEL 3 — MODULOS, CLASSES E SERVICOS
    // =====================================================================

    part def CameraService {
        doc /* Abre a camera, configura exposicao e entrega frames a 30 fps. */
    }

    part def FrameBuffer {
        doc /* Buffer circular de frames com descarte do mais antigo. */
    }

    part def ColorDetector {
        doc /* Segmenta regioes por cor no espaco HSV e filtra area minima. */
    }

    part def BalloonClassifier {
        doc /* Confirma bexiga, cor-alvo e ausencia de objeto nao alvo. */
    }

    part def SensorFusion {
        doc /* Filtra IMU, barometro e visao; publica estado a 20 Hz. */
    }

    part def AttitudeEstimator {
        doc /* Estima atitude e velocidade vertical. */
    }

    part def PoseEstimator {
        doc /* Estima posicao relativa e altitude com incerteza. */
    }

    part def DistanceEstimator {
        doc /* Estima distancia bexiga-envelope e sua incerteza. */
    }

    part def TargetSelector {
        doc /* Escolhe o alvo valido mais proximo e estavel. */
    }

    part def MissionPlanner {
        doc /* Planeja busca, aproximacao, permanencia e afastamento. */
    }

    part def TrajectoryGenerator {
        doc /* Gera waypoints suaves e limitados em velocidade. */
    }

    part def SafetySupervisor {
        doc /* Verifica obstaculos, tolerancias, tempo e energia. */
    }

    part def FailureHandler {
        doc /* Aborta, retorna ou paira conforme a falha detectada. */
    }

    part def EventLogger {
        doc /* Grava eventos com timestamp, alvo, distancia e estado. */
    }

    part def LogExporter {
        doc /* Exporta CSV/JSON e fecha o arquivo com integridade. */
    }

    part def DjiSdkAdapter {
        doc /* Adapta chamadas do app ao DJI Mobile SDK. */
    }

    part def CommandDispatcher {
        doc /* Serializa comandos, aplica timeout e trata resposta. */
    }

    part def TelemetryService {
        doc /* Assina telemetria e publica estado do enlace. */
    }

    part def LinkMonitor {
        doc /* Detecta perda de enlace por silencio e latencia. */
    }

    part def ConfigLoader {
        doc /* Le arquivo de configuracao versionado. */
    }

    part def ConfigValidator {
        doc /* Valida campos, faixas, unidades e versao. */
    }

    part def HoverController {
        doc /* Mantem posicao e compensa perturbacoes lentas. */
    }

    part def FlightCommandMapper {
        doc /* Converte waypoint em comando de velocidade/posicao. */
    }

    part def EscController {
        doc /* Converte potencia em sinal de ESC. */
    }

    part def MotorMixer {
        doc /* Distribui empuxo e torque entre os quatro motores. */
    }

    part def FrameModel {
        doc /* Modelo do chassi e limites geometricos. */
    }

    part def ArmModel {
        doc /* Modelo dos bracos e pontos de fixacao. */
    }

    part def CameraMount {
        doc /* Suporte fisico da camera. */
    }

    part def VibrationIsolator {
        doc /* Reducao de vibracao transmitida a camera. */
    }

    part def CameraPayload {
        doc /* Camera da missao e parametros de captura. */
    }

    part def FrameRecorder {
        doc /* Grava frames e metadados para auditoria. */
    }

    part def MissionLog {
        doc /* Estrutura de log da missao. */
    }

    part def ExportService {
        doc /* Exporta log e resultados para a estacao de solo. */
    }

    part def BatteryMonitor {
        doc /* Le tensao, corrente e temperatura. */
    }

    part def ChargeEstimator {
        doc /* Estima carga residual e autonomia. */
    }

    part def PowerDistribution {
        doc /* Distribui energia para avionica, camera e motores. */
    }

    part def VoltageRegulator {
        doc /* Regula tensao das cargas sensiveis. */
    }

    part def DroneNivel3 {
        doc /* Drone no nivel 3: funcoes do nivel 2 e modulos alocados. */
        part energia : EnergiaN2;
        part sensoriamento : SensoriamentoN2;
        part processamento : ProcessamentoN2;
        part comunicacao : ComunicacaoN2;
        part atuacao : AtuacaoN2;
        part estrutura : EstruturaN2;
        part cargaUtil : CargaUtilN2;
    }

    // =====================================================================
    // NIVEL 4 — CONTRATOS DAS FUNCOES FOLHA
    // =====================================================================

    action def CarregarConfiguracao {
        doc /* Le arquivo versionado e devolve configuracao validada.
              Taxa: no inicio. Unidade: nao se aplica.
              Erro: arquivo ausente, campo invalido ou versao incompativel.
              Teste: unidade com arquivos validos e invalidos. */
        in arquivo : String;
        out config : MissionConfig;
        out validacao : ConfigValidation;
    }

    action def CapturarFrame {
        doc /* Captura um frame da camera real ou simulada.
              Taxa: 30 fps. Unidade: pixel.
              Erro: timeout, frame corrompido ou camera indisponivel.
              Teste: mock de camera e injeção de falha. */
        out frameCapturado : CameraFrame;
    }

    action def DetectarBaloes {
        doc /* Detecta regioes candidatas a balao no frame.
              Taxa: 10 Hz. Unidade: pixel.
              Erro: imagem vazia, baixa luz ou resolucao insuficiente.
              Teste: conjunto de imagens rotuladas. */
        in frameEntrada : CameraFrame;
        in config : MissionConfig;
        out deteccoes : DetectionSet;
    }

    action def ClassificarCor {
        doc /* Classifica a cor da bexiga e rejeita cores nao alvo.
              Taxa: 10 Hz. Unidade: classe.
              Erro: cor fora da lista ou ambiguidade de matiz.
              Teste: matriz de confusao por cor e iluminacao. */
        in deteccoes : DetectionSet;
        out classe : BalloonClass;
        out confianca : Real;
    }

    action def EstimarPose {
        doc /* Estima atitude, posicao e altitude.
              Taxa: 20 Hz. Unidade: m e rad.
              Erro: sensor ausente ou salto de medida.
              Teste: injecao de falha e comparacao com referencia. */
        in sensores : SensorSample;
        in frameEntrada : CameraFrame;
        out pose : PoseEstimate;
    }

    action def EstimarDistancia {
        doc /* Estima distancia bexiga-envelope e incerteza.
              Taxa: 10 Hz. Unidade: m.
              Erro: deteccao invalida ou geometria inconsistente.
              Teste: comparacao com regua/laser independente. */
        in deteccoes : DetectionSet;
        in pose : PoseEstimate;
        out distancia : DistanceEstimate;
    }

    action def SelecionarAlvo {
        doc /* Escolhe alvo valido, estavel e mais proximo.
              Taxa: 10 Hz. Unidade: identificador.
              Erro: nenhum alvo valido ou alvo perdido.
              Teste: cenarios de um e de varios baloes. */
        in deteccoes : DetectionSet;
        in estado : MissionState;
        out alvo : TargetSelection;
    }

    action def PlanejarAproximacao {
        doc /* Planeja waypoint de aproximacao segura.
              Taxa: 10 Hz. Unidade: m.
              Erro: alvo perdido, obstaculo ou limite de area.
              Teste: simulacao com obstaculos e alvo movel. */
        in alvo : TargetSelection;
        in pose : PoseEstimate;
        in distancia : DistanceEstimate;
        out waypoint : WaypointPlan;
    }

    action def GerarComandoVoo {
        doc /* Converte waypoint em comando de voo limitado.
              Taxa: 20 a 50 Hz. Unidade: m/s e rad/s.
              Erro: comando fora de limite ou enlace indisponivel.
              Teste: SIL/HIL com limites de velocidade. */
        in plano : WaypointPlan;
        in pose : PoseEstimate;
        out comando : FlightCommand;
    }

    action def Supervisionar {
        doc /* Verifica tolerancias, obstaculos, tempo, enlace e energia.
              Taxa: 10 Hz. Unidade: m, s, %.
              Erro: colisao iminente, baixa energia ou perda de enlace.
              Teste: testes de falha e cenarios criticos. */
        in estado : MissionState;
        in distancia : DistanceEstimate;
        in obstaculos : ObstacleMap;
        in bateria : BatteryState;
        in enlace : TelemetryFrame;
        out veredito : SafetyVerdict;
    }

    action def ControlarPermanencia {
        doc /* Mantem a distancia dentro da faixa por 60 s continuos.
              Taxa: 10 a 20 Hz. Unidade: m e s.
              Erro: saiu da faixa, perdeu alvo ou tempo excedido.
              Teste: log de 60 s e reinicio do contador. */
        in distancia : DistanceEstimate;
        in tempo : Real;
        out comando : HoverCommand;
    }

    action def RegistrarEvento {
        doc /* Grava evento com timestamp, alvo, distancia e estado.
              Taxa: por evento. Unidade: nao se aplica.
              Erro: disco cheio ou arquivo corrompido.
              Teste: inspecao de CSV/JSON e teste de disco cheio. */
        in evento : LogEvent;
        out ack : CommandAck;
    }

    action def EnviarComando {
        doc /* Envia comando ao adaptador DJI e aguarda confirmacao.
              Taxa: por comando. Unidade: nao se aplica.
              Erro: timeout, perda de enlace ou recusa do SDK.
              Teste: mock do SDK e injeção de atraso. */
        in comando : FlightCommand;
        out ack : CommandAck;
    }

    part def Nivel4Contratos {
        doc /* Agrupamento das funcoes folha para a view do nivel 4. */
        action carregarConfiguracao : CarregarConfiguracao;
        action capturarFrame : CapturarFrame;
        action detectarBaloes : DetectarBaloes;
        action classificarCor : ClassificarCor;
        action estimarPose : EstimarPose;
        action estimarDistancia : EstimarDistancia;
        action selecionarAlvo : SelecionarAlvo;
        action planejarAproximacao : PlanejarAproximacao;
        action gerarComandoVoo : GerarComandoVoo;
        action supervisionar : Supervisionar;
        action controlarPermanencia : ControlarPermanencia;
        action registrarEvento : RegistrarEvento;
        action enviarComando : EnviarComando;
    }

    // =====================================================================
    // ESTADOS DA MISSAO DOS BALOES
    // =====================================================================

    state def EstadoMissaoP2 {
        doc /* Fluxo completo do Projeto 2: busca, selecao, aproximacao,
              permanencia, afastamento e proximo alvo, com falha segura. */
        state espera;
        state decolagem;
        state busca;
        state selecao;
        state aproximacao;
        state permanencia;
        state afastamento;
        state retorno;
        state pouso;
        state concluido;
        state falha;
    }

    part def ControleMissaoP2 {
        doc /* Transicoes nominais e de falha da missao dos baloes. */
        state modo : EstadoMissaoP2 {
            transition first espera then decolagem;
            transition first decolagem then busca;
            transition first busca then selecao;
            transition first selecao then aproximacao;
            transition first aproximacao then permanencia;
            transition first permanencia then afastamento;
            transition first afastamento then busca;
            transition first busca then retorno;
            transition first retorno then pouso;
            transition first pouso then concluido;
            transition first decolagem then falha;
            transition first busca then falha;
            transition first selecao then falha;
            transition first aproximacao then falha;
            transition first permanencia then falha;
            transition first afastamento then falha;
            transition first retorno then falha;
        }
    }

    // =====================================================================
    // VIEWS DOS NIVEIS 2, 3 E 4
    // =====================================================================

    view Nivel2 : InterconnectionView {
        doc /* Nivel 2: sete macroblocos e seus subsistemas. */
        expose DroneNivel2;
    }

    view Nivel3 : InterconnectionView {
        doc /* Nivel 3: funcoes do nivel 2 e modulos alocados. */
        expose DroneNivel3;
    }

    view Nivel4 : InterconnectionView {
        doc /* Nivel 4: contratos das funcoes folha. */
        expose Nivel4Contratos;
    }
}
