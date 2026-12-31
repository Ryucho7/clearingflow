package flow;

import java.util.*;
import org.springframework.boot.*;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.batch.core.*;
import org.springframework.batch.core.job.builder.JobBuilder;
import org.springframework.batch.core.repository.JobRepository;
import org.springframework.batch.core.step.builder.StepBuilder;
import org.springframework.batch.repeat.RepeatStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.PlatformTransactionManager;

/** 합성 승인 건과 가맹점 청구를 대조하고 일치한 묶음에만 지급 전표를 남긴다. */
@SpringBootApplication
public class ClearingLab {
    /** 배치 종료 코드를 전달해 실패를 성공으로 잘못 해석하지 않게 한다. */
    public static void main(String[] args){
        var context=SpringApplication.run(ClearingLab.class,args);
        System.exit(SpringApplication.exit(context));
    }

    /** 같은 차수의 재실행에서도 기존 지급 건은 유지한다. */
    @Bean
    Job payout(JobRepository repository,Step reconcile){
        return new JobBuilder("payout",repository).start(reconcile).build();
    }

    /** 차수는 실습용 청구 키다. 청구와 지급을 한 트랜잭션에서 읽고 반영한다. */
    @Bean
    Step reconcile(JobRepository repository,PlatformTransactionManager tx,JdbcTemplate db){
        return new StepBuilder("reconcile",repository).tasklet((contribution,context)->{
            int batch=Integer.parseInt(context.getStepContext().getJobParameters().get("batch").toString());
            // 이번 실습에서 청구 파일은 실행 전에 확정하며 도중에는 갱신되지 않는다.
            long billed=db.queryForObject("select amount from claim where id=? for update",Long.class,batch);
            long gross=db.queryForObject("select coalesce(sum(amount),0) from approved where batch=?",Long.class,batch);
            if(billed!=gross)throw new IllegalStateException("대사 차이로 지급 보류");
            // 거래별로 반올림해야 Python 견적과 원 단위까지 일치한다.
            int written=db.update("""
                    insert into payout(id,net,fee)
                    select id,amount-(amount*2+50)/100,(amount*2+50)/100
                    from approved where batch=? on conflict(id) do nothing
                    """,batch);
            long posted=db.queryForObject("""
                    select coalesce(sum(p.net+p.fee),0) from payout p join approved a on a.id=p.id
                    where a.batch=?
                    """,Long.class,batch);
            if(posted!=gross)throw new IllegalStateException("지급 전표 대조 실패");
            contribution.incrementWriteCount(written);
            System.out.println("정산 대조 완료 "+batch+" / "+written);
            return RepeatStatus.FINISHED;
        },tx).build();
    }
}
