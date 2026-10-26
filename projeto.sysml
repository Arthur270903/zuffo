package ExemploVeiculoEletrico {
    doc /* Exemplo simples de modelagem em SysML v2 */
    
    // Definição de partes
    part def VeiculoEletrico {
        attribute modelo : ScalarValues::String;
        attribute autonomiaKm : ScalarValues::Real;
        
        part motor : Motor[1];
        part bateria : Bateria[1];
        part rodas : Roda[4];
    }
    
    part def Motor {
        attribute potenciaKW : ScalarValues::Real;
        attribute eficiencia : ScalarValues::Real;
    }
    
    part def Bateria {
        attribute capacidadeKWh : ScalarValues::Real;
        attribute tensaoV : ScalarValues::Real;
    }
    
    part def Roda {
        attribute diametroPol : ScalarValues::Real;
        attribute pressaoPsi : ScalarValues::Real;
    }
    
    // Requisitos
    requirement def RequisitoAutonomia {
        doc /* O veículo deve possuir autonomia mínima definida */
        subject veiculo : VeiculoEletrico;
    }
    
    requirement def RequisitoSeguranca {
        doc /* O sistema elétrico deve possuir proteção contra sobrecarga */
        subject veiculo : VeiculoEletrico;
    }
}
